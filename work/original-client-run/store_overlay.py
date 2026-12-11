"""商城 overlay (OF_STORE_OVERLAY, default OFF): the loopback store page in a chrome-less window glued over the game's client area.

Option 1 of the owner's order: NO new binary. The system's own Edge (the App Paths registration, read-only) runs in app mode with:
- a temporary profile of its own, no first run, sync, extensions or background mode;
- a proxy setting that refuses every non-loopback request (a bound, never-listening loopback socket of ours as the proxy).
Our code (this module, ctypes only) does three things:
- It puts every Edge process in a Job object (KILL_ON_JOB_CLOSE), so nothing outlives close() or the front.
- It changes ITS OWN Edge window:
  - popup style;
  - tool window (no taskbar / alt-tab entry);
  - owner = the game window, so it stays just above the game and never above other apps;
  - a window region equal to the web-content child (Chrome_RenderWidgetHostHWND), which cuts away the title strip Edge app mode still draws
    inside its client area (measured with Edge 158 at 288 dpi: margins l,t,r,b = 17,84,15,16 px, i.e. a 28 DIP strip) and the border,
    so only the page is visible. The margins are re-read from the child after every placement (DPI changes).
- It follows the game rect from a polling thread:
  - move, resize and DPI, as physical pixels (per-monitor aware);
  - hidden while the game is minimised or another app is in front;
  - closed with the game.

It only READS the game window (IsWindow, GetClientRect, ClientToScreen, IsIconic, GetForegroundWindow). It never posts messages to the game,
never injects into it and never synthesises input. On close the overlay is hidden first, so Windows activates its owner (the game) by itself.
Exclusive fullscreen (SHQueryUserNotificationState == QUNS_RUNNING_D3D_FULL_SCREEN) -> open() returns 'fallback-browser'.
"""
import ctypes
import os
import shutil
import socket
import tempfile
import threading
import time
import winreg
from ctypes import wintypes as w
from pathlib import Path
from urllib.parse import urlsplit

u32 = ctypes.WinDLL('user32', use_last_error=True)
k32 = ctypes.WinDLL('kernel32', use_last_error=True)
gdi = ctypes.WinDLL('gdi32', use_last_error=True)
sh32 = ctypes.WinDLL('shell32', use_last_error=True)

GWL_STYLE, GWL_EXSTYLE, GWLP_HWNDPARENT = -16, -20, -8
WS_CAPTION, WS_THICKFRAME, WS_SYSMENU, WS_MINIMIZEBOX, WS_MAXIMIZEBOX, WS_POPUP = 0xC00000, 0x40000, 0x80000, 0x20000, 0x10000, 0x80000000
WS_EX_TOOLWINDOW, WS_EX_APPWINDOW = 0x80, 0x40000
SWP_NOACTIVATE, SWP_FRAMECHANGED, SWP_SHOWWINDOW, SWP_NOZORDER, SWP_NOOWNERZORDER = 0x10, 0x20, 0x40, 0x4, 0x200
SW_HIDE, SW_SHOWNOACTIVATE = 0, 4
QUNS_RUNNING_D3D_FULL_SCREEN = 3
SWITCHES = ('OF_STORE_OVERLAY',)

u32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
u32.GetWindowLongPtrW.argtypes = [w.HWND, ctypes.c_int]
u32.SetWindowLongPtrW.restype = ctypes.c_ssize_t
u32.SetWindowLongPtrW.argtypes = [w.HWND, ctypes.c_int, ctypes.c_ssize_t]
u32.SetWindowPos.argtypes = [w.HWND, w.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, w.UINT]
u32.GetForegroundWindow.restype = w.HWND
u32.GetAncestor.restype = w.HWND
u32.GetAncestor.argtypes = [w.HWND, w.UINT]
u32.GetWindow.restype = w.HWND
u32.GetWindow.argtypes = [w.HWND, w.UINT]
u32.GetDpiForWindow.argtypes = [w.HWND]
u32.IsWindow.argtypes = [w.HWND]
u32.IsIconic.argtypes = [w.HWND]
u32.IsWindowVisible.argtypes = [w.HWND]
u32.ShowWindow.argtypes = [w.HWND, ctypes.c_int]
u32.GetClientRect.argtypes = [w.HWND, ctypes.POINTER(w.RECT)]
u32.GetWindowRect.argtypes = [w.HWND, ctypes.POINTER(w.RECT)]
u32.ClientToScreen.argtypes = [w.HWND, ctypes.POINTER(w.POINT)]
u32.SetWindowRgn.argtypes = [w.HWND, w.HANDLE, w.BOOL]
u32.GetWindowThreadProcessId.argtypes = [w.HWND, ctypes.POINTER(w.DWORD)]
gdi.CreateRectRgn.restype = w.HANDLE
k32.CreateJobObjectW.restype = w.HANDLE
k32.OpenProcess.restype = w.HANDLE
EnumProc = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)


def enabled(name, env=None):
    if name not in SWITCHES:
        raise KeyError(name)
    return (os.environ if env is None else env).get(name, '0') == '1'


def set_dpi_aware():
    """Per-monitor v2 for THIS process, so every rect we read/write is in physical pixels on every monitor."""
    try:
        u32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    except (AttributeError, OSError):
        pass


def edge_path():
    for root in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        try:
            with winreg.OpenKey(root, r'SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\msedge.exe') as k:
                p = winreg.QueryValue(k, None)
                if p and Path(p).is_file():
                    return p
        except OSError:
            pass
    for p in (r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe', r'C:\Program Files\Microsoft\Edge\Application\msedge.exe'):
        if Path(p).is_file():
            return p
    return None


def exclusive_fullscreen():
    st = ctypes.c_int(0)
    try:
        if sh32.SHQueryUserNotificationState(ctypes.byref(st)) == 0:
            return st.value == QUNS_RUNNING_D3D_FULL_SCREEN
    except (AttributeError, OSError):
        pass
    return False


def edge_args(url, profile, rect, sink_port):
    """Navigation lock without unsupported switches (--host-rules makes Edge show a 'unsupported command-line flag' bar, measured):
    every non-loopback request goes to a proxy at 127.0.0.1:<sink_port>, a socket WE hold bound but never listening, so it is refused at
    once; 127.0.0.1 is bypassed (explicit list, loopback is also implicitly bypassed). No request ever leaves the machine."""
    u = urlsplit(url)
    if u.scheme != 'http' or u.hostname != '127.0.0.1':
        raise ValueError('overlay is loopback only')
    x, y, cx, cy = rect
    return ['--app=' + url, '--user-data-dir=' + str(profile), '--no-first-run', '--no-default-browser-check', '--disable-sync',
            '--disable-extensions', '--disable-background-mode', '--disable-component-update', '--disable-default-apps',
            '--disable-features=Translate,msEdgeSidebarV2,msImplicitSignin,msEdgeShopping,EdgeCollections',
            '--proxy-server=http://127.0.0.1:%d' % sink_port, '--proxy-bypass-list=127.0.0.1', '--noerrdialogs', '--no-pings',
            '--window-position=%d,%d' % (x, y), '--window-size=%d,%d' % (cx, cy)]


def sink_socket():
    """A loopback port that is bound (so nobody else can take it) but never listens: connections to it are refused immediately."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(('127.0.0.1', 0))
    return s


def content_child(hwnd):
    """Edge's web-content child window (Chrome_RenderWidgetHostHWND) -> its rect relative to the top-level window, or None."""
    found = []

    def cb(h, _):
        cls = ctypes.create_unicode_buffer(64)
        u32.GetClassNameW(h, cls, 64)
        if cls.value == 'Chrome_RenderWidgetHostHWND' and u32.IsWindowVisible(h):
            found.append(h)
        return True
    u32.EnumChildWindows(hwnd, EnumProc(cb), 0)
    if not found:
        return None
    o, c = w.RECT(), w.RECT()
    u32.GetWindowRect(hwnd, ctypes.byref(o)); u32.GetWindowRect(found[0], ctypes.byref(c))
    if c.right - c.left < 50 or c.bottom - c.top < 50:
        return None
    return c.left - o.left, c.top - o.top, (o.right - o.left) - (c.right - o.left), (o.bottom - o.top) - (c.bottom - o.top)


class STARTUPINFO(ctypes.Structure):
    _fields_ = [('cb', w.DWORD), ('r', w.LPWSTR), ('d', w.LPWSTR), ('t', w.LPWSTR), ('x', w.DWORD), ('y', w.DWORD), ('xs', w.DWORD),
                ('ys', w.DWORD), ('xc', w.DWORD), ('yc', w.DWORD), ('fa', w.DWORD), ('fl', w.DWORD), ('sw', w.WORD), ('cr', w.WORD),
                ('lr', ctypes.c_void_p), ('i', w.HANDLE), ('o', w.HANDLE), ('e', w.HANDLE)]


class PROCINFO(ctypes.Structure):
    _fields_ = [('hp', w.HANDLE), ('ht', w.HANDLE), ('pid', w.DWORD), ('tid', w.DWORD)]


class IOC(ctypes.Structure):
    _fields_ = [(n, ctypes.c_ulonglong) for n in ('r', 'w', 'o', 'rt', 'wt', 'ot')]


class BASIC_LIMIT(ctypes.Structure):
    _fields_ = [('pt', ctypes.c_longlong), ('jt', ctypes.c_longlong), ('flags', w.DWORD), ('minws', ctypes.c_size_t), ('maxws', ctypes.c_size_t),
                ('active', w.DWORD), ('aff', ctypes.c_size_t), ('prio', w.DWORD), ('sched', w.DWORD)]


class EXT_LIMIT(ctypes.Structure):
    _fields_ = [('basic', BASIC_LIMIT), ('io', IOC), ('pml', ctypes.c_size_t), ('jml', ctypes.c_size_t), ('ppm', ctypes.c_size_t),
                ('pjm', ctypes.c_size_t)]


JOB_KILL_ON_CLOSE = 0x2000


def job_pids(job):
    class L(ctypes.Structure):
        _fields_ = [('n', w.DWORD), ('m', w.DWORD), ('ids', ctypes.c_size_t * 256)]
    lst = L()
    if not k32.QueryInformationJobObject(w.HANDLE(job), 3, ctypes.byref(lst), ctypes.sizeof(lst), None):
        return []
    return [int(lst.ids[i]) for i in range(lst.m)]


def top_windows(pids):
    out = []

    def cb(h, _):
        pid = w.DWORD()
        u32.GetWindowThreadProcessId(h, ctypes.byref(pid))
        if pid.value in pids and u32.IsWindowVisible(h):
            cls = ctypes.create_unicode_buffer(64)
            u32.GetClassNameW(h, cls, 64)
            if cls.value == 'Chrome_WidgetWin_1':
                out.append(h)
        return True
    u32.EnumWindows(EnumProc(cb), 0)
    return out


def client_rect_screen(hwnd):
    r = w.RECT()
    if not u32.GetClientRect(hwnd, ctypes.byref(r)):
        return None
    p = w.POINT(0, 0)
    u32.ClientToScreen(hwnd, ctypes.byref(p))
    return p.x, p.y, r.right, r.bottom


def layout(client, dpi):
    """Overlay rect inside the game client area: a game-window-like panel (1180x760 at 96 dpi), never larger than 94 % of the client."""
    x, y, cw, ch = client
    s = dpi / 96.0
    cx = min(int(1180 * s), int(cw * 0.94))
    cy = min(int(760 * s), int(ch * 0.94))
    return x + (cw - cx) // 2, y + (ch - cy) // 2, cx, cy


class Overlay:
    def __init__(self, game_hwnd_provider, profile_root=None, log=print, poll=0.03):
        self.game = game_hwnd_provider        # () -> HWND of the game (int) or 0
        self.profile_root = Path(profile_root or tempfile.gettempdir())
        self.log = log
        self.poll = poll
        self.lock = threading.RLock()
        self.job = None; self.pi = None; self.hwnd = None; self.profile = None; self.thread = None; self.stop_ev = threading.Event()
        self.state = 'closed'; self.inset = (0, 0, 0, 0); self.sink = None

    # -- lifecycle
    def open(self, url, timeout=15.0):
        with self.lock:
            if self.state == 'open':
                return 'already-open'
            g = int(self.game() or 0)
            if not g or not u32.IsWindow(g):
                return 'no-game-window'
            if exclusive_fullscreen():
                return 'fallback-browser'
            exe = edge_path()
            if not exe:
                return 'fallback-browser'
            set_dpi_aware()
            rect = layout(client_rect_screen(g), u32.GetDpiForWindow(g) or 96)
            self.profile = Path(tempfile.mkdtemp(prefix='store-overlay-', dir=str(self.profile_root)))
            self.sink = sink_socket()
            args = edge_args(url, self.profile, rect, self.sink.getsockname()[1])
            cmd = '"%s" %s' % (exe, ' '.join('"%s"' % a if ' ' in a else a for a in args))
            self.job = k32.CreateJobObjectW(None, None)
            lim = EXT_LIMIT(); lim.basic.flags = JOB_KILL_ON_CLOSE
            k32.SetInformationJobObject(w.HANDLE(self.job), 9, ctypes.byref(lim), ctypes.sizeof(lim))
            si = STARTUPINFO(); si.cb = ctypes.sizeof(si); self.pi = PROCINFO()
            buf = ctypes.create_unicode_buffer(cmd)
            if not k32.CreateProcessW(None, buf, None, None, False, 0x4 | 0x01000000, None, None, ctypes.byref(si), ctypes.byref(self.pi)):
                # 0x01000000 CREATE_BREAKAWAY_FROM_JOB only matters if WE run in a job; retry without it
                if not k32.CreateProcessW(None, buf, None, None, False, 0x4, None, None, ctypes.byref(si), ctypes.byref(self.pi)):
                    self._cleanup(); return 'edge-start-failed'
            k32.AssignProcessToJobObject(w.HANDLE(self.job), w.HANDLE(self.pi.hp))
            k32.ResumeThread(w.HANDLE(self.pi.ht))
            t0 = time.time()
            while time.time() - t0 < timeout:
                hs = top_windows(set(job_pids(self.job)))
                if hs:
                    self.hwnd = hs[0]; break
                time.sleep(0.05)
            if not self.hwnd:
                self._cleanup(); return 'no-edge-window'
            self._adopt(g, rect)
            self.state = 'open'
            self.stop_ev.clear()
            self.thread = threading.Thread(target=self._follow, name='store-overlay', daemon=True)
            self.thread.start()
            return 'open'

    def _adopt(self, g, rect):
        h = self.hwnd
        st = u32.GetWindowLongPtrW(h, GWL_STYLE)
        u32.SetWindowLongPtrW(h, GWL_STYLE, (st & ~(WS_CAPTION | WS_THICKFRAME | WS_SYSMENU | WS_MINIMIZEBOX | WS_MAXIMIZEBOX)) | WS_POPUP)
        ex = u32.GetWindowLongPtrW(h, GWL_EXSTYLE)
        u32.SetWindowLongPtrW(h, GWL_EXSTYLE, (ex | WS_EX_TOOLWINDOW) & ~WS_EX_APPWINDOW)
        u32.SetWindowLongPtrW(h, GWLP_HWNDPARENT, g)          # owner = game: above it, never above other apps, hidden with it
        self._place(rect, frame=True)
        t0 = time.time()
        while time.time() - t0 < 3.0:                          # the content child appears once the renderer is up
            m = content_child(h)
            if m:
                break
            time.sleep(0.05)
        self._measure(rect)

    def _measure(self, rect):
        """Re-read the content child's margins; if they changed, re-place so that exactly the page fills `rect`."""
        m = content_child(self.hwnd)
        if m and m != self.inset:
            self.inset = m
            self._place(rect)
            return True
        return False

    def _place(self, rect, frame=False):
        x, y, cx, cy = rect
        l, t, r, b = self.inset
        flags = SWP_NOACTIVATE | SWP_NOOWNERZORDER | SWP_NOZORDER | (SWP_FRAMECHANGED if frame else 0)
        u32.SetWindowPos(self.hwnd, None, x - l, y - t, cx + l + r, cy + t + b, flags)
        # region in window coordinates = the page area only (a new region each time; the system owns it after SetWindowRgn)
        u32.SetWindowRgn(self.hwnd, gdi.CreateRectRgn(l, t, l + cx, t + cy) if (l or t or r or b) else None, True)

    def page_rect(self):
        """Screen rect of what the user sees (window rect minus the cut margins)."""
        o = w.RECT(); u32.GetWindowRect(self.hwnd, ctypes.byref(o))
        l, t, r, b = self.inset
        return o.left + l, o.top + t, o.right - r, o.bottom - b

    def _follow(self):
        last = None
        while not self.stop_ev.wait(self.poll):
            with self.lock:
                if self.state != 'open':
                    return
                g = int(self.game() or 0)
                if not g or not u32.IsWindow(g):
                    self.log('STORE overlay: game window gone -> close')
                    self._close_locked(); return
                if not u32.IsWindow(self.hwnd):
                    self._close_locked(); return
                fg = u32.GetForegroundWindow() or 0
                mine = fg in (g, self.hwnd) or (fg and u32.GetAncestor(fg, 3) in (g, self.hwnd))
                if u32.IsIconic(g) or not mine or exclusive_fullscreen():
                    if u32.IsWindowVisible(self.hwnd):
                        u32.ShowWindow(self.hwnd, SW_HIDE)
                    continue
                c = client_rect_screen(g)
                rect = layout(c, u32.GetDpiForWindow(g) or 96)
                if rect != last or not u32.IsWindowVisible(self.hwnd):
                    self._place(rect)
                    self._measure(rect)                  # DPI change -> Edge's strip height changes
                    if not u32.IsWindowVisible(self.hwnd):
                        u32.ShowWindow(self.hwnd, SW_SHOWNOACTIVATE)
                    last = rect

    def close(self):
        with self.lock:
            return self._close_locked()

    def _close_locked(self):
        was = self.state
        self.state = 'closed'
        self.stop_ev.set()
        if self.hwnd and u32.IsWindow(self.hwnd):
            u32.ShowWindow(self.hwnd, SW_HIDE)                 # the active owned window disappears -> Windows activates its owner
        self._cleanup()
        return 'closed' if was == 'open' else 'not-open'

    def _cleanup(self):
        if self.job:
            k32.TerminateJobObject(w.HANDLE(self.job), 0)
            t0 = time.time()
            while job_pids(self.job) and time.time() - t0 < 5:
                time.sleep(0.05)
            k32.CloseHandle(w.HANDLE(self.job)); self.job = None
        if self.pi:
            for hnd in (self.pi.hp, self.pi.ht):
                if hnd:
                    k32.CloseHandle(w.HANDLE(hnd))
            self.pi = None
        self.hwnd = None
        self.inset = (0, 0, 0, 0)
        if self.sink:
            self.sink.close(); self.sink = None
        if self.profile:
            for _ in range(40):
                shutil.rmtree(self.profile, ignore_errors=True)
                if not self.profile.exists():
                    break
                time.sleep(0.1)
            self.profile = None

    def toggle(self, url):
        return self.close() if self.state == 'open' else self.open(url)


FALLBACK = ('fallback-browser', 'no-game-window', 'edge-start-failed', 'no-edge-window')
INSTANCE = None


def install(srv, log=print, pid_provider=None, profile_root=None, browser=None):
    """Front glue (OF_STORE_OVERLAY=1, called once by store_web.ensure_started): one Overlay for the store server.
    - The game window is found from the pid the launcher wrote into the session file (store_web.note_game_pid), read-only.
    - srv.overlay_action(action, row) serves POST api/overlay (page Esc / close button, overlay-ping.exe) and chat `store web`.
    - When the overlay cannot be used (exclusive fullscreen, no Edge, no game window) a toggle/open falls back to the browser tab.
    - Temporary profiles live under logs/store-overlay/; leftovers of a crashed front are removed here; atexit closes the overlay
      (and the job object's KILL_ON_JOB_CLOSE ends Edge even if the front is killed)."""
    global INSTANCE
    import atexit
    import store_web as sw
    root = Path(profile_root or (sw.HERE / 'logs' / 'store-overlay'))
    root.mkdir(parents=True, exist_ok=True)
    for old in root.glob('store-overlay-*'):
        shutil.rmtree(old, ignore_errors=True)
    pid_provider = pid_provider or sw.session_pid
    cache = dict(pid=0, h=0)

    def game():
        pid = pid_provider()
        if pid != cache['pid'] or not (cache['h'] and u32.IsWindow(cache['h'])):
            cache['pid'], cache['h'] = pid, (find_game_window(pid) if pid else 0)
        return cache['h']
    for old in root.glob('store-host-*'):
        shutil.rmtree(old, ignore_errors=True)
    # HOOKS.md 11: our own host window (store-host.exe, WebView2) first; this module's Edge app-mode window second; the browser tab last
    chain = []
    try:
        import store_host
        host = store_host.HostOverlay(game, profile_root=root, log=log)
        if host.available():
            chain.append(('host', host))
        else:
            log('STORE overlay: store-host.exe or the WebView2 runtime not found -> Edge app-mode overlay')
    except ImportError:
        pass
    ov = Overlay(game, profile_root=root, log=log)
    chain.append(('edge', ov))
    url = srv.url() + '?overlay=1'
    browser = browser or (lambda: sw.open_in_browser(srv.url()))

    def current():
        return next((o for _, o in chain if o.state == 'open'), None)

    def action(a, row=None):
        cur = current()
        if a == 'close' or (a == 'toggle' and cur is not None):
            return cur.close() if cur is not None else 'not-open'
        if cur is not None:
            return 'already-open'
        r = 'no-overlay'
        for name, o in chain:
            r = o.open(url)
            if r == 'open':
                return 'open (%s)' % name
            log('STORE overlay %s: %s' % (name, r))
            if r in ('fallback-browser', 'no-game-window'):
                break                                  # exclusive fullscreen / no game: no overlay can help
        browser()
        return r + ' (browser)'
    srv.overlay_action = action
    for _, o in chain:
        atexit.register(o.close)
    INSTANCE = chain[0][1]
    return INSTANCE


def find_game_window(pid):
    """The game's top-level window by its process id (from launch_mem's stdout). Read-only enumeration."""
    out = []

    def cb(h, _):
        p = w.DWORD()
        u32.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value == pid and u32.IsWindowVisible(h) and not u32.GetWindow(h, 4):   # GW_OWNER == 0: a real top-level window
            out.append(h)
        return True
    u32.EnumWindows(EnumProc(cb), 0)
    return out[0] if out else 0
