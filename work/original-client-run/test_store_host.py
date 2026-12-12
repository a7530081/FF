"""Checks for store-host.exe (our own WebView2 page window) through store_host.HostOverlay, against a DUMMY top-level window created here
(never the game). One loopback store server and one loopback "trap" listener (both random ports) are started and closed; the trap counts
any request the navigation lock should have stopped. No input is sent anywhere; Esc is a DOM event dispatched inside our own page.
Run: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 test_store_host.py --host <dir with store-host.exe> [--shot DIR]"""
import ctypes
import http.server
import json
import struct
import subprocess
import sys
import threading
import time
import zlib
from ctypes import wintypes as w
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
REPO = Path('D:/Download/remake')
import store_overlay as so   # noqa: E402
import store_host as sh      # noqa: E402
import store_web as sw       # noqa: E402

FAILS = []


def check(name, cond, info=''):
    print(('PASS ' if cond else 'FAIL ') + name + ('' if cond else ' ' + str(info)))
    if not cond:
        FAILS.append(name)


args = sys.argv[1:]
SHOT = Path(args[args.index('--shot') + 1]) if '--shot' in args else None
HOSTDIR = Path(args[args.index('--host') + 1]) if '--host' in args else HERE / 'store-host'
DATA = next((p for p in (REPO / 'work/lane-store-impl/web/out', HERE / 'store-web') if (p / 'data.json').is_file()), HERE / 'store-web')
u32, k32, gdi = so.u32, so.k32, so.gdi
so.set_dpi_aware()

def force_foreground(hwnd, secs=5.0):
    """SetForegroundWindow is refused for a process that is not in front (suite runs). Follow in the host/overlay only
    positions while the game is in front, so make the dummy foreground (ALT tap + thread attach)."""
    end = time.time() + secs
    while time.time() < end:
        fg = u32.GetForegroundWindow()
        if fg == hwnd:
            return True
        me = k32.GetCurrentThreadId()
        other = u32.GetWindowThreadProcessId(fg, None) if fg else 0
        if other and other != me:
            u32.AttachThreadInput(me, other, True)
        u32.keybd_event(0x12, 0, 0, 0); u32.keybd_event(0x12, 0, 2, 0)
        u32.BringWindowToTop(hwnd); u32.SetForegroundWindow(hwnd)
        if other and other != me:
            u32.AttachThreadInput(me, other, False)
        time.sleep(0.2)
    return u32.GetForegroundWindow() == hwnd


def wait_until(pred, secs=8.0):
    end = time.time() + secs
    while time.time() < end:
        v = pred()
        if v:
            return v
        time.sleep(0.1)
    return pred()
u32.GetWindowRgn.argtypes = [w.HWND, w.HANDLE]
gdi.DeleteObject.argtypes = [w.HANDLE]

# ---------------------------------------------------------------- dummy "game" window
WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
u32.DefWindowProcW.restype = ctypes.c_ssize_t
u32.DefWindowProcW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
u32.CreateWindowExW.restype = w.HWND
u32.CreateWindowExW.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, w.HWND,
                                w.HANDLE, w.HINSTANCE, ctypes.c_void_p]


class WNDCLASS(ctypes.Structure):
    _fields_ = [('style', w.UINT), ('proc', WNDPROC), ('ce', ctypes.c_int), ('we', ctypes.c_int), ('inst', w.HINSTANCE), ('icon', w.HANDLE),
                ('cur', w.HANDLE), ('bg', w.HANDLE), ('menu', w.LPCWSTR), ('name', w.LPCWSTR)]


proc = WNDPROC(lambda h, m, wp, lp: u32.DefWindowProcW(h, m, wp, lp))
DUMMY = {}


def dummy_thread():
    wc = WNDCLASS(); wc.proc = proc; wc.name = 'StoreHostDummyGame'; wc.bg = gdi.GetStockObject(4)
    wc.inst = k32.GetModuleHandleW(None)
    u32.RegisterClassW(ctypes.byref(wc))
    h = u32.CreateWindowExW(0, 'StoreHostDummyGame', 'dummy game (store host test)', 0x10CF0000, 60, 40, 2600, 1500, None, None, wc.inst, None)
    DUMMY['h'] = h
    u32.SetForegroundWindow(h)
    msg = w.MSG()
    while u32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        u32.TranslateMessage(ctypes.byref(msg)); u32.DispatchMessageW(ctypes.byref(msg))


threading.Thread(target=dummy_thread, daemon=True).start()
for _ in range(100):
    if DUMMY.get('h'):
        break
    time.sleep(0.02)
G = DUMMY['h']
check('dummy game window created', bool(G))


def wrect(h):
    r = w.RECT(); u32.GetWindowRect(h, ctypes.byref(r)); return r.left, r.top, r.right, r.bottom


def png(path, hwnd):
    r = w.RECT(); u32.GetWindowRect(hwnd, ctypes.byref(r)); cx, cy = r.right - r.left, r.bottom - r.top
    hdc = u32.GetDC(None); mdc = gdi.CreateCompatibleDC(hdc); bmp = gdi.CreateCompatibleBitmap(hdc, cx, cy); gdi.SelectObject(mdc, bmp)
    u32.PrintWindow(hwnd, mdc, 2)

    class BIH(ctypes.Structure):
        _fields_ = [('sz', w.DWORD), ('w', ctypes.c_long), ('h', ctypes.c_long), ('pl', w.WORD), ('bc', w.WORD), ('cp', w.DWORD),
                    ('si', w.DWORD), ('x', ctypes.c_long), ('y', ctypes.c_long), ('cu', w.DWORD), ('ci', w.DWORD)]
    bi = BIH(); bi.sz = ctypes.sizeof(bi); bi.w = cx; bi.h = -cy; bi.pl = 1; bi.bc = 32
    buf = ctypes.create_string_buffer(cx * cy * 4)
    gdi.GetDIBits(mdc, bmp, 0, cy, buf, ctypes.byref(bi), 0)
    gdi.DeleteObject(bmp); gdi.DeleteDC(mdc); u32.ReleaseDC(None, hdc)
    raw = buf.raw
    rows = b''.join(b'\0' + bytes(x for i in range(0, cx * 4, 4) for x in (raw[y * cx * 4 + i + 2], raw[y * cx * 4 + i + 1], raw[y * cx * 4 + i]))
                    for y in range(cy))
    ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    Path(path).write_bytes(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', cx, cy, 8, 2, 0, 0, 0)) + ch(b'IDAT', zlib.compress(rows, 6)) + ch(b'IEND', b''))
    return cx, cy


class BE:
    def online(self): return True
    def state(self): return dict(store={'mountOrders': [1]}, inventory=[], balance=4321, mailbox=0)
    def buy(self, *a, **k): return None


TRAP = []


class Trap(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):
        TRAP.append(self.path); self.send_response(204); self.end_headers()
    do_POST = do_GET


trap = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Trap)
threading.Thread(target=trap.serve_forever, daemon=True).start()
tport = trap.server_address[1]

web = sw.StoreWeb(lambda: BE(), dict(port=sw.free_port(), token='hostTESThostTESThostTEST'), data_dir=DATA, src_dir=HERE / 'store-web-src',
                  log=lambda *a: None).start()
url = web.url() + '?overlay=1'
root = REPO / 'work/lane-store-impl/build/host-profiles'
root.mkdir(parents=True, exist_ok=True)
logs = []
ov = sh.HostOverlay(lambda: G, exe=HOSTDIR / 'store-host.exe', profile_root=root, log=logs.append, test=True)
web.overlay_action = lambda a, row: ov.close() if a == 'close' else ov.toggle(url) if a == 'toggle' else ov.open(url)


def alive(pids):
    out = []
    for p in pids:
        hp = k32.OpenProcess(0x1000, False, p)
        if hp:
            code = w.DWORD(); k32.GetExitCodeProcess(w.HANDLE(hp), ctypes.byref(code)); k32.CloseHandle(w.HANDLE(hp))
            if code.value == 259:
                out.append(p)
    return out


def our_webview_procs():
    r = subprocess.run(['powershell', '-NoProfile', '-Command',
                        "(Get-CimInstance Win32_Process -Filter \"Name='msedgewebview2.exe' or Name='store-host.exe'\" | "
                        "Where-Object { $_.CommandLine -match 'store-host' }).Count"], capture_output=True, text=True)
    return int((r.stdout or '0').strip() or 0)


try:
    check('WebView2 runtime installed (%s)' % sh.runtime_version(), sh.runtime_version() is not None)
    check('host built with the loader next to it', ov.available())
    t0 = time.time()
    r = ov.open(url)
    check('host opens and the page loads (%.1fs)' % (time.time() - t0), r == 'open', (r, ov.events[-5:] if ov.events else logs[-3:]))
    if r == 'open':
        h = ov.hwnd
        cl = ctypes.create_unicode_buffer(64); u32.GetClassNameW(h, cl, 64)
        pid = w.DWORD(); u32.GetWindowThreadProcessId(h, ctypes.byref(pid))
        check('the window is OUR process (store-host.exe), not a browser window', pid.value == ov.proc.pid, (pid.value, cl.value))
        check('token not on the host command line', 'hostTEST' not in ' '.join(ov.proc.args))
        time.sleep(1.5)
        st = u32.GetWindowLongPtrW(h, so.GWL_STYLE); ex = u32.GetWindowLongPtrW(h, so.GWL_EXSTYLE)
        check('popup, no caption / frame', st & so.WS_POPUP and not st & (so.WS_CAPTION | so.WS_THICKFRAME), hex(st))
        check('tool window (no taskbar / alt-tab entry)', ex & so.WS_EX_TOOLWINDOW and not ex & so.WS_EX_APPWINDOW, hex(ex))
        check('owner = game window', u32.GetWindow(h, 4) == G)
        rg = gdi.CreateRectRgn(0, 0, 0, 0)
        check('no window region (nothing cropped)', u32.GetWindowRgn(h, rg) == 0)
        gdi.DeleteObject(rg)
        for _ in range(40):
            if ov.has('shown') or u32.IsWindowVisible(h):
                break
            time.sleep(0.05)
        c = so.client_rect_screen(G); want = so.layout(c, u32.GetDpiForWindow(G) or 96)
        got = wrect(h)
        check('window exactly on the planned rect in the game client area', got == (want[0], want[1], want[0] + want[2], want[1] + want[3]), (got, want))
        check('page is our origin', json.loads(ov.eval('location.origin') or 'null') == 'http://127.0.0.1:%d' % web.port)
        check('page sees the WebView2 host bridge (Esc/× go to the host)', json.loads(ov.eval('!!(window.chrome && chrome.webview)') or 'false'))
        time.sleep(1.0)
        if SHOT:
            SHOT.mkdir(parents=True, exist_ok=True)
            print('screenshot', SHOT / 'host-open.png', png(SHOT / 'host-open.png', h))
            ov.eval("document.querySelector('.list').scrollTop = 400; document.querySelectorAll('.card')[4] && document.querySelectorAll('.card')[4].click(); 1")
            time.sleep(0.8)
            print('screenshot', SHOT / 'host-scrolled.png', png(SHOT / 'host-scrolled.png', h))
        # ---- navigation lock (the trap is loopback but another origin: nothing may reach it)
        n0 = len(ov.events)
        ov.eval("fetch('http://127.0.0.1:%d/fetch').catch(()=>0); new Image().src='http://127.0.0.1:%d/img'; 1" % (tport, tport))
        ov.eval("window.open('http://127.0.0.1:%d/popup'); 1" % tport)
        ov.eval("location.href='http://127.0.0.1:%d/nav'; 1" % tport)
        time.sleep(1.5)
        ev = ov.events[n0:]
        check('other-origin navigation also refused by the request filter (fetch / image stop earlier, at the page CSP)',
              any(e.startswith('req-blocked') for e in ev), ev)
        check('other-origin navigation and new window cancelled', sum(e.startswith('nav-blocked') for e in ev) >= 2, ev)
        check('nothing reached the other origin', TRAP == [], TRAP)
        check('still on our page after the blocked navigation', json.loads(ov.eval('location.origin') or 'null') == 'http://127.0.0.1:%d' % web.port)
        # ---- follow / hide
        u32.SetWindowPos(G, None, 160, 100, 2300, 1300, so.SWP_NOZORDER | so.SWP_NOACTIVATE)
        check('dummy is foreground (Follow only positions while the game is in front)', force_foreground(G))
        def _want():
            c = so.client_rect_screen(G); want = so.layout(c, u32.GetDpiForWindow(G) or 96)
            return (want[0], want[1], want[0] + want[2], want[1] + want[3])
        check('follows the game window move/resize', bool(wait_until(lambda: wrect(h) == _want())), (wrect(h), _want()))
        u32.ShowWindow(G, 6); time.sleep(0.4)
        check('hidden while the game is minimised', not u32.IsWindowVisible(h))
        u32.ShowWindow(G, 9); time.sleep(0.6)
        fg = u32.GetForegroundWindow()
        check('shown again with the game in front (if Windows gave the dummy the foreground)', u32.IsWindowVisible(h) or fg not in (G, h), (fg, G, h))
        # ---- Esc inside our page -> host closes itself; focus back to the game; nothing left
        pids = so.job_pids(ov.job); prof = ov.profile
        check('host + WebView2 processes all in our job (%d)' % len(pids), len(pids) >= 2)
        check('per-launch user data folder exists', prof and prof.exists())
        ov.eval("document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape'})); 1")
        for _ in range(100):
            if ov.state == 'closed' and ov.proc is None:
                break
            time.sleep(0.05)
        check('Esc in the page -> host closed', ov.state == 'closed' and any(e.startswith('closed page') for e in ov.events), ov.events[-3:])
        time.sleep(0.3)
        check('no host / WebView2 process left', not alive(pids), alive(pids))
        check('user data folder removed', not prof.exists(), prof)
        print('foreground after close:', u32.GetForegroundWindow(), 'dummy', G)
        # ---- close through the front API (the ping exe / chat path)
        check('reopen', ov.open(url) == 'open')
        import urllib.request as _u
        rq = _u.Request(web.url() + 'api/overlay', data=b'{"action":"close"}', method='POST',
                        headers={'Content-Type': 'application/json', 'X-Store-Token': web.token})
        check('POST api/overlay close -> closed', json.loads(_u.urlopen(rq, timeout=15).read())['result'] == 'closed' and ov.proc is None)
        # ---- front gone (stdin EOF) -> host closes itself and removes its folder
        check('reopen', ov.open(url) == 'open')
        p, prof, pids = ov.proc, ov.profile, so.job_pids(ov.job)
        p.stdin.close()
        try:
            p.wait(10)
        except subprocess.TimeoutExpired:
            pass
        time.sleep(0.5)
        check('stdin EOF (front gone) -> host exits by itself, folder removed', p.poll() is not None and not prof.exists()
              and any(e.startswith('closed front-gone') for e in ov.events), ov.events[-3:])
        check('stdin EOF -> no WebView2 process left', not alive(pids), alive(pids))
        ov.close()
        # ---- game window gone -> host closes
        check('reopen', ov.open(url) == 'open')
        prof = ov.profile
        u32.PostMessageW(G, 0x0010, 0, 0)        # WM_CLOSE to OUR dummy window
        for _ in range(200):
            if ov.state == 'closed' and ov.proc is None:
                break
            time.sleep(0.05)
        check('game window gone -> host closed, folder removed', ov.state == 'closed' and not prof.exists()
              and any(e.startswith('closed game-gone') for e in ov.events), ov.events[-3:])
finally:
    ov.close()
    web.stop()
    trap.shutdown(); trap.server_close()
time.sleep(0.5)
check('no store-host / WebView2 process of ours on the machine', our_webview_procs() == 0)
check('no leftover profile folder', not any(root.glob('store-host-*')), list(root.glob('store-host-*')))
print('%d failed' % len(FAILS) if FAILS else 'ALL PASS')
sys.exit(1 if FAILS else 0)
