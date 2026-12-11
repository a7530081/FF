"""商城 overlay, primary path (OF_STORE_OVERLAY): OUR OWN embedded page window, store-host.exe (WebView2), driven from the front.

Same interface as store_overlay.Overlay (open / close / toggle / state / hwnd), so store_overlay.install can chain:
    store-host (this) -> Edge app-mode overlay (store_overlay.Overlay) -> browser tab (section 9).
- The host is started with --game <hwnd> --udf <per-launch temp dir> --origin http://127.0.0.1:<port>; the URL with the token goes over
  stdin, never on the command line.
- The host is put into a Job object (KILL_ON_JOB_CLOSE) BEFORE it is given the URL (it waits for that line before creating anything), so
  the host and every WebView2 process it starts die with the job: on close(), on the front's exit, or if the front is killed. The host
  also closes itself on stdin EOF (parent watch).
- The host only reads the game window; this module only reads it too (find_game_window / IsWindow / SHQueryUserNotificationState).
"""
import ctypes
import os
import shutil
import subprocess
import tempfile
import threading
import time
import winreg
from ctypes import wintypes as w
from pathlib import Path
from urllib.parse import urlsplit

import store_overlay as so

HERE = Path(__file__).resolve().parent
HOST_EXE = HERE / 'store-host' / 'store-host.exe'          # tools/store/build_store_host.py output (local build, not in Git)
WV2_CLIENT = r'SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}'
k32 = so.k32


def runtime_version():
    """Installed WebView2 Runtime (Evergreen) version from the EdgeUpdate client key (read-only), or None."""
    for root, key in ((winreg.HKEY_LOCAL_MACHINE, WV2_CLIENT), (winreg.HKEY_CURRENT_USER, WV2_CLIENT.replace('WOW6432Node\\', ''))):
        try:
            with winreg.OpenKey(root, key) as k:
                v = winreg.QueryValueEx(k, 'pv')[0]
                if v and v != '0.0.0.0':
                    return v
        except OSError:
            pass
    return None


def origin_of(url):
    u = urlsplit(url)
    if u.scheme != 'http' or u.hostname != '127.0.0.1' or u.username or not u.port:
        raise ValueError('host overlay is loopback only')
    return 'http://127.0.0.1:%d' % u.port


class HostOverlay:
    def __init__(self, game_hwnd_provider, exe=HOST_EXE, profile_root=None, log=print, test=False):
        self.game = game_hwnd_provider
        self.exe = Path(exe)
        self.profile_root = Path(profile_root or tempfile.gettempdir())
        self.log = log
        self.test = test
        self.lock = threading.RLock()
        self.state = 'closed'
        self.proc = None; self.job = None; self.profile = None; self.hwnd = None
        self.events = []                       # every stdout line of the current host (tests / log)
        self.cv = threading.Condition()

    def available(self):
        return self.exe.is_file() and (self.exe.parent / 'WebView2Loader.dll').is_file() and runtime_version() is not None

    def _wait(self, pred, timeout):
        end = time.time() + timeout
        with self.cv:
            while not pred():
                left = end - time.time()
                if left <= 0:
                    return False
                self.cv.wait(left)
        return True

    def has(self, prefix):
        return any(e.startswith(prefix) for e in list(self.events))

    def open(self, url, timeout=20.0):
        with self.lock:
            if self.state == 'open':
                return 'already-open'
            origin = origin_of(url)
            g = int(self.game() or 0)
            if not g or not so.u32.IsWindow(g):
                return 'no-game-window'
            if so.exclusive_fullscreen():
                return 'fallback-browser'
            if not self.available():
                return 'host-unavailable'
            self.profile = Path(tempfile.mkdtemp(prefix='store-host-', dir=str(self.profile_root)))
            self.job = k32.CreateJobObjectW(None, None)
            lim = so.EXT_LIMIT(); lim.basic.flags = so.JOB_KILL_ON_CLOSE
            k32.SetInformationJobObject(w.HANDLE(self.job), 9, ctypes.byref(lim), ctypes.sizeof(lim))
            env = dict(os.environ)
            env.pop('STORE_HOST_TEST', None)
            if self.test:
                env['STORE_HOST_TEST'] = '1'
            self.events = []
            try:
                self.proc = subprocess.Popen([str(self.exe), '--game', str(g), '--udf', str(self.profile), '--origin', origin],
                                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env,
                                             cwd=str(self.exe.parent), creationflags=0x08000000)   # CREATE_NO_WINDOW
            except OSError as e:
                self.log('STORE host start failed: %r' % (e,)); self._cleanup(); return 'host-start-failed'
            if not k32.AssignProcessToJobObject(w.HANDLE(self.job), w.HANDLE(int(self.proc._handle))):
                self.log('STORE host: job assignment failed'); self._cleanup(); return 'host-start-failed'
            threading.Thread(target=self._reader, args=(self.proc,), name='store-host-out', daemon=True).start()
            self._send('url ' + url)                 # the token travels here, not on the command line
            ok = self._wait(lambda: self.has('ready') or self.has('error') or self.has('closed') or self.proc.poll() is not None, timeout)
            if not ok or not self.has('ready'):
                self.log('STORE host did not become ready: %s' % self.events[-3:]); self._cleanup(); return 'host-start-failed'
            h = next((e for e in self.events if e.startswith('hwnd ')), None)
            self.hwnd = int(h.split()[1]) if h else None
            self.state = 'open'
            return 'open'

    def _send(self, line):
        try:
            self.proc.stdin.write((line + '\n').encode('utf-8')); self.proc.stdin.flush()
            return True
        except (OSError, ValueError, AttributeError):
            return False

    def _reader(self, proc):
        try:
            self._read(proc)
        except (OSError, ValueError):            # stdout closed by _cleanup
            pass
        with self.cv:
            self.cv.notify_all()

    def _read(self, proc):
        for raw in proc.stdout:
            line = raw.decode('utf-8', 'replace').rstrip('\r\n')
            with self.cv:
                self.events.append(line); self.cv.notify_all()
            if line.startswith(('closed', 'error', 'nav-blocked', 'req-blocked')):
                self.log('STORE host: %s' % line)
            if line.startswith('closed'):
                threading.Thread(target=self._host_closed, args=(proc,), daemon=True).start()

    def _host_closed(self, proc):
        """The host closed itself (Esc / ×, game window gone, browser exit): clean up on our side as well."""
        try:
            proc.wait(5)
        except subprocess.TimeoutExpired:
            pass
        with self.lock:
            if self.proc is proc:
                self.state = 'closed'
                self._cleanup()

    def eval(self, js, timeout=10.0):
        """Test aid (STORE_HOST_TEST=1 only): run script in OUR page, return the JSON text."""
        n = len(self.events)
        self._send('eval ' + js)
        self._wait(lambda: any(e.startswith('eval-result') for e in self.events[n:]), timeout)
        return next((e[12:] for e in self.events[n:] if e.startswith('eval-result')), None)

    def close(self):
        with self.lock:
            was = self.state
            self.state = 'closed'
            if self.proc is not None:
                if self.proc.poll() is None and self._send('close'):
                    try:
                        self.proc.wait(8)
                    except subprocess.TimeoutExpired:
                        pass
                self._cleanup()
            return 'closed' if was == 'open' else 'not-open'

    def _cleanup(self):
        if self.job:
            k32.TerminateJobObject(w.HANDLE(self.job), 0)
            t0 = time.time()
            while so.job_pids(self.job) and time.time() - t0 < 5:
                time.sleep(0.05)
            k32.CloseHandle(w.HANDLE(self.job)); self.job = None
        if self.proc is not None:
            for s in (self.proc.stdin, self.proc.stdout):
                try:
                    s.close()
                except OSError:
                    pass
            self.proc = None
        self.hwnd = None
        if self.profile:
            for _ in range(50):
                shutil.rmtree(self.profile, ignore_errors=True)
                if not self.profile.exists():
                    break
                time.sleep(0.1)
            self.profile = None

    def toggle(self, url):
        return self.close() if self.state == 'open' else self.open(url)
