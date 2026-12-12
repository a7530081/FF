"""Checks for store_overlay.py with the system Edge against a DUMMY top-level window created here (never the game). Starts one loopback store
server on a random port (fake backend) and one Edge app window inside a job; closes both and verifies nothing is left.
Shows windows on the desktop for a few seconds; sends no input anywhere.
Run: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 test_store_overlay.py [--shot DIR]"""
import ctypes
import struct
import sys
import threading
import time
import zlib
from ctypes import wintypes as w
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / 'tools' / 'store'))
REPO = Path('D:/Download/remake')
import store_overlay as so   # noqa: E402
import store_web as sw       # noqa: E402

FAILS = []


def check(name, cond, info=''):
    print(('PASS ' if cond else 'FAIL ') + name + ('' if cond else ' ' + str(info)))
    if not cond:
        FAILS.append(name)


args = sys.argv[1:]
SHOT = Path(args[args.index('--shot') + 1]) if '--shot' in args else None
PING = Path(args[args.index('--ping') + 1]) if '--ping' in args else None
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

# ---------------------------------------------------------------- dummy "game" window (own thread + message loop)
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
    wc = WNDCLASS(); wc.proc = proc; wc.name = 'StoreOverlayDummyGame'; wc.bg = gdi.GetStockObject(4)
    wc.inst = k32.GetModuleHandleW(None)
    u32.RegisterClassW(ctypes.byref(wc))
    h = u32.CreateWindowExW(0, 'StoreOverlayDummyGame', 'dummy game (store overlay test)', 0x10CF0000, 80, 60, 1400, 900, None, None, wc.inst, None)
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


def png(path, hwnd, inset=(0, 0, 0, 0)):
    """PrintWindow (PW_RENDERFULLCONTENT) of OUR overlay window -> PNG of the part the window region leaves visible."""
    r = w.RECT(); u32.GetWindowRect(hwnd, ctypes.byref(r)); cx, cy = r.right - r.left, r.bottom - r.top
    l0, t0, r0, b0 = inset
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
    ow, oh = cx - l0 - r0, cy - t0 - b0
    rows = b''.join(b'\0' + bytes(x for i in range(l0 * 4, (l0 + ow) * 4, 4) for x in (raw[y * cx * 4 + i + 2], raw[y * cx * 4 + i + 1], raw[y * cx * 4 + i]))
                    for y in range(t0, t0 + oh))
    ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    Path(path).write_bytes(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', ow, oh, 8, 2, 0, 0, 0)) + ch(b'IDAT', zlib.compress(rows, 6)) + ch(b'IEND', b''))
    return ow, oh


class BE:
    def online(self): return True
    def state(self): return dict(store={'mountOrders': [1]}, inventory=[], balance=4321, mailbox=0)
    def buy(self, *a, **k): return None


port = sw.free_port()
web = sw.StoreWeb(lambda: BE(), dict(port=port, token='overlayTESToverlayTEST1'), data_dir=DATA, src_dir=HERE / 'store-web-src', log=lambda *a: None).start()
url = web.url() + '?overlay=1'
ov = so.Overlay(lambda: G, profile_root=REPO / 'work/lane-store-impl/build', log=print)
web.overlay_action = lambda action, row: ov.close() if action == 'close' else ov.toggle(url) if action == 'toggle' else ov.open(url)
try:
    check('Edge found through App Paths', bool(so.edge_path()))
    t0 = time.time()
    r = ov.open(url)
    check('overlay opens (%.1fs)' % (time.time() - t0), r == 'open', r)
    if r == 'open':
        h = ov.hwnd
        time.sleep(2.5)                          # let the page load
        st = u32.GetWindowLongPtrW(h, so.GWL_STYLE); ex = u32.GetWindowLongPtrW(h, so.GWL_EXSTYLE)
        check('no caption / frame styles, popup', not (st & (so.WS_CAPTION | so.WS_THICKFRAME)) and st & so.WS_POPUP, hex(st))
        check('tool window (no taskbar / alt-tab entry)', ex & so.WS_EX_TOOLWINDOW and not ex & so.WS_EX_APPWINDOW, hex(ex))
        check('owner = game window', u32.GetWindow(h, 4) == G)
        force_foreground(G)
        wait_until(lambda: ov.inset[1] > 0)      # follow thread measures the renderer child once the game is in front
        c = so.client_rect_screen(G); want = so.layout(c, u32.GetDpiForWindow(G) or 96)
        got = ov.page_rect()
        print('content margins cut by the window region (l,t,r,b):', ov.inset, 'dpi', u32.GetDpiForWindow(G))
        check('Edge title strip measured and cut (top margin > 0)', ov.inset[1] > 0, ov.inset)
        check('visible page exactly on the planned rect inside the game client area',
              got == (want[0], want[1], want[0] + want[2], want[1] + want[3]) and got[0] >= c[0] and got[1] >= c[1]
              and got[2] <= c[0] + c[2] and got[3] <= c[1] + c[3], (got, want, c))
        if SHOT:
            SHOT.mkdir(parents=True, exist_ok=True)
            print('screenshot', SHOT / 'overlay-open.png', png(SHOT / 'overlay-open.png', h, ov.inset))
        import socket
        s = socket.socket(); s.settimeout(1)
        check('navigation-lock proxy port refuses at once (bound, not listening)', s.connect_ex(('127.0.0.1', ov.sink.getsockname()[1])) != 0)
        s.close()
        a = ' '.join(so.edge_args('http://127.0.0.1:1/x', Path('p'), (0, 0, 1, 1), 2))
        check('no unsupported Edge switch (host-rules) and no non-loopback proxy', '--host-rules' not in a and '--proxy-server=http://127.0.0.1:2' in a)
        try:
            so.edge_args('http://example.invalid/', Path('p'), (0, 0, 1, 1), 2); bad = False
        except ValueError:
            bad = True
        check('refuses a non-loopback start URL', bad)
        # follow a move/resize of the game window (our dummy)
        u32.SetWindowPos(G, None, 200, 120, 1300, 860, so.SWP_NOZORDER | so.SWP_NOACTIVATE)
        check('dummy is foreground (Follow only positions while the game is in front)', force_foreground(G))
        def _want():
            c = so.client_rect_screen(G); want = so.layout(c, u32.GetDpiForWindow(G) or 96)
            return (want[0], want[1], want[0] + want[2], want[1] + want[3])
        check('follows the game window move/resize', bool(wait_until(lambda: ov.page_rect() == _want())), (ov.page_rect(), _want()))
        u32.ShowWindow(G, 6)                     # SW_MINIMIZE on OUR dummy
        time.sleep(0.4)
        check('hidden while the game is minimised', not u32.IsWindowVisible(h))
        u32.ShowWindow(G, 9)                     # SW_RESTORE
        time.sleep(0.6)
        fg = u32.GetForegroundWindow()
        check('shown again when the game is back in front (if Windows gave the dummy the foreground)', u32.IsWindowVisible(h) or fg not in (G, h),
              (fg, G, h))
        pids = so.job_pids(ov.job)
        prof = ov.profile
        check('every Edge process is in our job (%d)' % len(pids), len(pids) >= 1)
        check('temporary profile under our folder', prof and prof.exists())
        # close the way the page's Esc / close button and the ping helper do: POST api/overlay (tool form: token header, no Origin)
        import json as _j
        import urllib.request as _u
        rq = _u.Request(web.url() + 'api/overlay', data=_j.dumps({'action': 'close'}).encode(), method='POST',
                        headers={'Content-Type': 'application/json', 'X-Store-Token': web.token})
        bad = _u.Request(web.url() + 'api/overlay', data=b'{"action":"close"}', method='POST',
                         headers={'Content-Type': 'application/json', 'X-Store-Token': web.token, 'Origin': 'http://evil.example'})
        try:
            _u.urlopen(bad, timeout=5); xs = False
        except _u.HTTPError as e:
            xs = e.code == 403
        check('api/overlay refuses a foreign Origin', xs and ov.state == 'open')
        r = _j.loads(_u.urlopen(rq, timeout=10).read()).get('result')
        time.sleep(0.5)
        alive = []
        for p in pids:
            hp = k32.OpenProcess(0x1000, False, p)
            if hp:
                code = w.DWORD(); k32.GetExitCodeProcess(w.HANDLE(hp), ctypes.byref(code)); k32.CloseHandle(w.HANDLE(hp))
                if code.value == 259:
                    alive.append(p)
        check('close: no Edge process left', r == 'closed' and not alive, alive)
        check('close: temporary profile removed', not prof.exists(), prof)
        check('close: overlay window gone', not u32.IsWindow(h))
        fg = u32.GetForegroundWindow()
        print('foreground after close:', fg, 'dummy', G, '(focus return needs the dummy to have been foreground; recorded, not asserted)')
        # the WebURL path: ShellExecute (as the client's 0xde700 does) on overlay-ping.exe -> POST toggle -> overlay opens; again -> closes
        if PING and PING.is_file():
            import os
            sess = REPO / 'work/lane-store-impl/build/overlay-test-session.json'
            sess.write_text(_j.dumps(dict(port=web.port, token=web.token)), encoding='utf-8')
            os.environ['OF_STORE_WEB_SESSION'] = str(sess)
            tgt = sw.overlay_ping_target(PING)
            check('WebURL target is the ASCII absolute ping exe path', tgt(19) == str(PING.resolve()))
            fp, page = sw.weburl_page(dict(port=web.port, token=web.token), target=tgt)
            check('WebURL page rows point at the ping exe in overlay mode', page.count(str(PING.resolve()).encode('ascii')) >= 30
                  and b'127.0.0.1' not in page and b'ffxiv.com' not in page, page.count(b'.exe'))
            os.startfile(str(PING))
            for _ in range(200):
                if ov.state == 'open' and ov.hwnd and u32.IsWindowVisible(ov.hwnd):
                    break
                time.sleep(0.05)
            check('ShellExecute(ping exe) -> overlay open', ov.state == 'open')
            time.sleep(1.0)
            os.startfile(str(PING))
            for _ in range(100):
                if ov.state == 'closed':
                    break
                time.sleep(0.05)
            check('ShellExecute(ping exe) again -> overlay closed', ov.state == 'closed')
            sess.unlink()
        # game window closes -> overlay closes
        r = ov.open(url)
        check('reopen', r == 'open', r)
        prof = ov.profile
        u32.PostMessageW(G, 0x0010, 0, 0)        # WM_CLOSE to OUR dummy window
        time.sleep(1.5)
        check('game window gone -> overlay closed, profile removed', ov.state == 'closed' and not prof.exists())
finally:
    ov.close()
    web.stop()
print('%d failed' % len(FAILS) if FAILS else 'ALL PASS')
sys.exit(1 if FAILS else 0)
