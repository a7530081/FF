"""E16 live-batch watcher (read-only window enumeration + watchdog). Never sends input, never touches the display.

    python -I -B dx_watch.py <game dir> <flag file> <max game seconds> [poll seconds]

Watches every ffxiv_dx11.exe whose image path lies under <game dir> (the unmodified copy the batch launched through run_e3.ps1; the
batch refuses to start while any game process exists, so these are only processes the batch started). For each such process it
enumerates the top-level windows (EnumWindows / GetWindowThreadProcessId / GetClassNameW / child GetWindowTextW). When a dialog of
class #32770 whose texts contain "DirectX" appears (E15 MEASURED: 「DirectX 出現異常錯誤。(10000000)」), it writes
'DXDIALOG <pid> <texts>' to <flag file> and terminates that game process at once (the dialog is never clicked). Watchdog: a game process
alive longer than <max game seconds> is terminated and 'WATCHDOG <pid>' is written. Exits when <flag file>.stop exists.
"""
import ctypes
import ctypes.wintypes as wt
import os
import sys
import time

k32 = ctypes.WinDLL('kernel32', use_last_error=True)
u32 = ctypes.WinDLL('user32', use_last_error=True)
TH32CS_SNAPPROCESS = 0x2
PROCESS_QUERY_LIMITED_INFORMATION, PROCESS_TERMINATE = 0x1000, 0x0001


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [('dwSize', wt.DWORD), ('cntUsage', wt.DWORD), ('th32ProcessID', wt.DWORD), ('th32DefaultHeapID', ctypes.c_size_t),
                ('th32ModuleID', wt.DWORD), ('cntThreads', wt.DWORD), ('th32ParentProcessID', wt.DWORD), ('pcPriClassBase', ctypes.c_long),
                ('dwFlags', wt.DWORD), ('szExeFile', ctypes.c_wchar * 260)]


def image_path(pid):
    h = k32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not h:
        return ''
    try:
        buf = ctypes.create_unicode_buffer(1024); n = wt.DWORD(1024)
        return buf.value if k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)) else ''
    finally:
        k32.CloseHandle(h)


def game_pids(game_dir):
    snap = k32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    out = []
    try:
        e = PROCESSENTRY32W(); e.dwSize = ctypes.sizeof(e)
        ok = k32.Process32FirstW(snap, ctypes.byref(e))
        while ok:
            if e.szExeFile.lower() == 'ffxiv_dx11.exe' and image_path(e.th32ProcessID).lower().startswith(game_dir.lower()):
                out.append(e.th32ProcessID)
            ok = k32.Process32NextW(snap, ctypes.byref(e))
    finally:
        k32.CloseHandle(snap)
    return out


WNDENUMPROC = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)


def _text(h):
    buf = ctypes.create_unicode_buffer(512); u32.GetWindowTextW(h, buf, 512); return buf.value


def _cls(h):
    buf = ctypes.create_unicode_buffer(256); u32.GetClassNameW(h, buf, 256); return buf.value


def dialogs(pids):
    """[(pid, [texts])] for #32770 top-level windows of the given processes (read-only)."""
    found = []

    def top(h, _):
        pid = wt.DWORD(); u32.GetWindowThreadProcessId(h, ctypes.byref(pid))
        if pid.value in pids and _cls(h) == '#32770':
            texts = [_text(h)]

            def child(c, _):
                texts.append(_text(c)); return True
            u32.EnumChildWindows(h, WNDENUMPROC(child), 0)
            found.append((pid.value, [t for t in texts if t]))
        return True
    u32.EnumWindows(WNDENUMPROC(top), 0)
    return found


def terminate(pid):
    h = k32.OpenProcess(PROCESS_TERMINATE, False, pid)
    if h:
        k32.TerminateProcess(h, 1); k32.CloseHandle(h)


def is_dx_dialog(texts):
    return any('directx' in t.lower() for t in texts)


def main():
    game_dir, flag, max_s = os.path.abspath(sys.argv[1]), sys.argv[2], float(sys.argv[3])
    poll = float(sys.argv[4]) if len(sys.argv) > 4 else 0.5
    first = {}
    while not os.path.exists(flag + '.stop'):
        now = time.time()
        pids = set(game_pids(game_dir))
        for p in pids:
            first.setdefault(p, now)
        for pid, texts in dialogs(pids):
            if is_dx_dialog(texts):
                with open(flag, 'a', encoding='utf-8') as f:
                    f.write('DXDIALOG %d %s\n' % (pid, ' | '.join(texts)))
                terminate(pid)
        for p in pids:
            if now - first[p] > max_s:
                with open(flag, 'a', encoding='utf-8') as f:
                    f.write('WATCHDOG %d alive %.0f s > %.0f s\n' % (p, now - first[p], max_s))
                terminate(p)
        time.sleep(poll)


if __name__ == '__main__':
    if len(sys.argv) == 2 and sys.argv[1] == '--selftest':
        # offline: the text test only (no window or process is touched)
        assert is_dx_dialog(['FINAL FANTASY XIV', 'DirectX 出現異常錯誤。(10000000)'])
        assert not is_dx_dialog(['FINAL FANTASY XIV', '要以Local Tester登入嗎？'])
        print('dx_watch selftest ok')
    else:
        main()
