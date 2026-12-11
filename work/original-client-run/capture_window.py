# Capture the game window to PNG without sending any input (stage E3 run-book). Python stdlib + ctypes, Windows only.
#   python -B capture_window.py --pid 1234 --out logs\shot.png
#   python -B capture_window.py --pid 1234 --out logs\e3-%02d.png --every 10 --count 12
# Method: PrintWindow(PW_RENDERFULLCONTENT=2) into a DIB. A DX11 flip-model swap chain often comes back black that way,
# so if the frame is (nearly) uniform the script falls back to copying the window's screen rectangle from the desktop DC
# (needs the window to be visible and unobscured; nothing is clicked, focused or moved). The method used is printed.
import argparse, ctypes, os, struct, sys, time, zlib
from ctypes import wintypes as w

u32 = ctypes.WinDLL('user32', use_last_error=True); g32 = ctypes.WinDLL('gdi32')
try:
    u32.SetProcessDPIAware()
except Exception:
    pass

class BIH(ctypes.Structure):
    _fields_ = [('biSize', w.DWORD), ('biWidth', w.LONG), ('biHeight', w.LONG), ('biPlanes', w.WORD), ('biBitCount', w.WORD),
                ('biCompression', w.DWORD), ('biSizeImage', w.DWORD), ('biXPelsPerMeter', w.LONG), ('biYPelsPerMeter', w.LONG),
                ('biClrUsed', w.DWORD), ('biClrImportant', w.DWORD)]

u32.GetWindowDC.restype = w.HDC; u32.GetDC.restype = w.HDC
g32.CreateCompatibleDC.restype = w.HDC; g32.CreateCompatibleBitmap.restype = w.HBITMAP; g32.SelectObject.restype = w.HGDIOBJ
for f, a in [(u32.GetWindowDC, [w.HWND]), (u32.GetDC, [w.HWND]), (u32.ReleaseDC, [w.HWND, w.HDC]), (g32.CreateCompatibleDC, [w.HDC]),
             (g32.CreateCompatibleBitmap, [w.HDC, ctypes.c_int, ctypes.c_int]), (g32.SelectObject, [w.HDC, w.HGDIOBJ]),
             (g32.DeleteObject, [w.HGDIOBJ]), (g32.DeleteDC, [w.HDC]), (u32.PrintWindow, [w.HWND, w.HDC, w.UINT]),
             (g32.BitBlt, [w.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, w.HDC, ctypes.c_int, ctypes.c_int, w.DWORD]),
             (g32.GetDIBits, [w.HDC, w.HBITMAP, w.UINT, w.UINT, ctypes.c_void_p, ctypes.c_void_p, w.UINT])]:
    f.argtypes = a

class PE32(ctypes.Structure):
    _fields_ = [('dwSize', w.DWORD), ('cntUsage', w.DWORD), ('th32ProcessID', w.DWORD), ('th32DefaultHeapID', ctypes.c_void_p),
                ('th32ModuleID', w.DWORD), ('cntThreads', w.DWORD), ('th32ParentProcessID', w.DWORD), ('pcPriClassBase', w.LONG),
                ('dwFlags', w.DWORD), ('szExeFile', ctypes.c_wchar * 260)]

def pids_of(exe_name):
    k = ctypes.WinDLL('kernel32'); k.CreateToolhelp32Snapshot.restype = w.HANDLE
    snap = k.CreateToolhelp32Snapshot(2, 0); e = PE32(); e.dwSize = ctypes.sizeof(PE32); out = set()
    ok = k.Process32FirstW(snap, ctypes.byref(e))
    while ok:
        if e.szExeFile.lower() == exe_name.lower():
            out.add(e.th32ProcessID)
        ok = k.Process32NextW(snap, ctypes.byref(e))
    k.CloseHandle(snap)
    return out

def find_window(pid=None, title=None, pids=None):
    found = []
    @ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    def cb(h, _):
        if not u32.IsWindowVisible(h):
            return True
        p = w.DWORD(); u32.GetWindowThreadProcessId(h, ctypes.byref(p))
        buf = ctypes.create_unicode_buffer(256); u32.GetWindowTextW(h, buf, 256)
        r = w.RECT(); u32.GetWindowRect(h, ctypes.byref(r))
        if (pid and p.value == pid) or (pids and p.value in pids) or (title and title.lower() in buf.value.lower()):
            found.append(((r.right - r.left) * (r.bottom - r.top), h, buf.value))
        return True
    u32.EnumWindows(cb, 0)
    return max(found)[1:] if found else (None, None)

def grab(hwnd):
    r = w.RECT(); u32.GetWindowRect(hwnd, ctypes.byref(r)); W, H = r.right - r.left, r.bottom - r.top
    if W <= 0 or H <= 0:
        raise RuntimeError('window has no area (minimised?)')
    def dib(src_dc, use_print):
        mdc = g32.CreateCompatibleDC(src_dc); bmp = g32.CreateCompatibleBitmap(src_dc, W, H); old = g32.SelectObject(mdc, bmp)
        ok = u32.PrintWindow(hwnd, mdc, 2) if use_print else g32.BitBlt(mdc, 0, 0, W, H, src_dc, r.left, r.top, 0x00CC0020)
        g32.SelectObject(mdc, old)           # GetDIBits requires the bitmap NOT to be selected into a DC
        bi = BIH(); bi.biSize = ctypes.sizeof(BIH); bi.biWidth = W; bi.biHeight = -H; bi.biPlanes = 1; bi.biBitCount = 32
        buf = ctypes.create_string_buffer(W * H * 4); lines = g32.GetDIBits(mdc, bmp, 0, H, buf, ctypes.byref(bi), 0)
        g32.DeleteObject(bmp); g32.DeleteDC(mdc)
        ok = bool(ok) and lines == H
        return bool(ok), buf.raw
    wdc = u32.GetWindowDC(hwnd)
    try:
        ok, px = dib(wdc, True)
    finally:
        u32.ReleaseDC(hwnd, wdc)
    method = 'PrintWindow'
    if not ok or uniform(px):
        sdc = u32.GetDC(None)
        try:
            ok, px = dib(sdc, False)
        finally:
            u32.ReleaseDC(None, sdc)
        method = 'screen-region (PrintWindow black/failed; window must be visible)'
    return W, H, px, method

def uniform(px):
    sample = px[::4 * 997]
    return len(set(sample)) <= 2

def write_png(path, W, H, bgra):
    raw = bytearray()
    for y in range(H):
        row = bgra[y * W * 4:(y + 1) * W * 4]
        rgb = bytearray(W * 3); rgb[0::3] = row[2::4]; rgb[1::3] = row[1::4]; rgb[2::3] = row[0::4]
        raw += b'\0' + rgb
    def chunk(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0))
                + chunk(b'IDAT', zlib.compress(bytes(raw), 6)) + chunk(b'IEND', b''))

def shoot(a, out, label=''):
    hwnd, title = find_window(a.pid, a.title, pids_of(a.process) if a.process else None)
    if not hwnd:
        print('%s no window yet' % time.strftime('%H:%M:%S'), flush=True); return
    t = time.time()
    try:
        W, H, px, method = grab(hwnd)
    except RuntimeError as ex:
        print('%s capture failed: %s' % (time.strftime('%H:%M:%S'), ex), flush=True); return
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    write_png(out, W, H, px)
    # E7: epoch time of the grab start, so a frame can be tied to the server log lines
    print('%s t=%.3f %s %dx%d via %s title=%r%s' % (time.strftime('%H:%M:%S'), t, out, W, H, method, title, (' trigger=' + label) if label else ''), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pid', type=int); ap.add_argument('--title', default='')
    ap.add_argument('--process', default='', help='image name, e.g. ffxiv_dx11.exe (preferred: a folder window titled like the game cannot match)')
    ap.add_argument('--out', required=True, help='PNG path; may contain %%02d for the shot number')
    ap.add_argument('--every', type=float, default=0); ap.add_argument('--count', type=int, default=1)
    # E7: event-triggered bursts. The protocol front appends "<epoch> <label>" lines to this file (bridge_front._shot); each new
    # line takes --burst frames --burst-every apart, saved next to --out as <stem>-t<NN>-<k>.png. Polled every 50 ms.
    ap.add_argument('--trigger', default=''); ap.add_argument('--burst', type=int, default=4); ap.add_argument('--burst-every', type=float, default=0.15)
    a = ap.parse_args()
    if not (a.pid or a.title or a.process):
        ap.error('give --process, --pid or --title')
    stem = (a.out.split('%')[0] if '%' in a.out else os.path.splitext(a.out)[0]).rstrip('-_')
    seen = 0
    if a.trigger and os.path.exists(a.trigger):
        seen = os.path.getsize(a.trigger)
    nburst = 0
    for i in range(a.count):
        out = a.out % i if '%' in a.out else a.out
        shoot(a, out)
        if i + 1 >= a.count:
            break
        until = time.time() + a.every
        while True:
            if a.trigger and os.path.exists(a.trigger) and os.path.getsize(a.trigger) > seen:
                with open(a.trigger, 'rb') as f:
                    f.seek(seen); new = f.read(); seen += len(new)
                label = new.decode('utf-8', 'replace').strip().splitlines()[-1] if new.strip() else ''
                for k in range(max(1, a.burst)):
                    shoot(a, '%s-t%02d-%d.png' % (stem, nburst, k), label)
                    time.sleep(a.burst_every)
                nburst += 1
            left = until - time.time()
            if left <= 0:
                break
            time.sleep(min(0.05, left) if a.trigger else left)

if __name__ == '__main__':
    main()
