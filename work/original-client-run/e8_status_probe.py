# E8 item 4: READ-ONLY memory probe of the local player's StatusManager in a running game copy (no writes, no input).
# usage: python -B e8_status_probe.py <pid> <seconds> <every> <out.txt>
# Layout (static analysis 2026-12-06, work/original-client-study/e8_findings.txt; MEASURED slots/writer 0x8616e0, manager =
# Character+0x23a0 from vt[0x268]/vt[0x270], vtable alignment INFERRED): LocalPlayer = *(u64*)(base+0x2918AF0);
# 60 slots of 16 B at LocalPlayer+0x23a8 {u16 id, u16 param, f32 seconds, u64 source}; count byte at LocalPlayer+0x23a0+0x3d8.
import ctypes, struct, sys, time
from ctypes import wintypes as w

LOCAL_PLAYER = 0x2918AF0
k = ctypes.WinDLL('kernel32', use_last_error=True); nt = ctypes.WinDLL('ntdll')


class PBI(ctypes.Structure):
    _fields_ = [('es', ctypes.c_void_p), ('peb', ctypes.c_void_p), ('am', ctypes.c_void_p), ('bp', ctypes.c_void_p), ('upid', ctypes.c_void_p), ('ipid', ctypes.c_void_p)]


k.OpenProcess.restype = w.HANDLE; k.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
k.ReadProcessMemory.argtypes = [w.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
nt.NtQueryInformationProcess.argtypes = [w.HANDLE, ctypes.c_ulong, ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p]


def read(h, addr, n):
    buf = ctypes.create_string_buffer(n); got = ctypes.c_size_t()
    if not k.ReadProcessMemory(h, addr, buf, n, ctypes.byref(got)) or got.value != n:
        return None
    return buf.raw


def main():
    pid, seconds, every, out = int(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
    h = k.OpenProcess(0x0010 | 0x1000, False, pid)        # PROCESS_VM_READ | PROCESS_QUERY_LIMITED_INFORMATION only
    if not h:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        pbi = PBI(); assert nt.NtQueryInformationProcess(h, 0, ctypes.byref(pbi), ctypes.sizeof(pbi), None) == 0
        base = struct.unpack('<Q', read(h, pbi.peb + 0x10, 8))[0]
        t0 = time.time(); last = None
        with open(out, 'a', encoding='utf-8') as f:
            while time.time() - t0 < seconds:
                raw = read(h, base + LOCAL_PLAYER, 8)
                lp = struct.unpack('<Q', raw)[0] if raw else 0
                line = 'no local player'
                if lp:
                    slots = read(h, lp + 0x23a8, 60 * 16); cnt = read(h, lp + 0x23a0 + 0x3d8, 1)
                    if slots:
                        st = [struct.unpack_from('<HHfQ', slots, 16 * i) for i in range(60)]
                        live = [(s[0], s[1], round(s[2], 1), hex(s[3])) for s in st if s[0]]
                        line = 'lp=%#x count=%s statuses=%s' % (lp, cnt[0] if cnt else '?', live)
                if line != last:
                    f.write('%.3f %s\n' % (time.time(), line)); f.flush(); last = line
                time.sleep(every)
    finally:
        k.CloseHandle(h)


if __name__ == '__main__':
    main()
