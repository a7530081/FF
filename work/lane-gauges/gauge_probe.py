# lane-gauges: READ-ONLY memory probe of the job gauge in a running game copy (no writes, no input). NOT YET RUN LIVE.
# usage: python -B gauge_probe.py <pid> <seconds> <every> <out.txt>
# Logs on change: JobGaugeManager (base+0x290de00, 0x60 bytes: +0 CurrentGauge ptr, +8 vtable, +0x10.. gauge data, +0x58 ClassJobId),
# PlayerState (base+0x2940648) ClassJob byte +0x7e, current level u16 +0x88, synced level u16 +0x15c, trait/action cache dirty
# bytes +0x8c0/+0x8c1, and the local character's ClassJob (LocalPlayer base+0x2918AF0 -> +0x1a0 CharacterData +0x2a).
# All offsets MEASURED-STATIC (work/lane-gauges/gauge-wire.md, work/original-client-run/level_packets.py). Pattern copied from
# work/original-client-run/e8_status_probe.py (PROCESS_VM_READ | PROCESS_QUERY_LIMITED_INFORMATION only).
import ctypes, struct, sys, time
from ctypes import wintypes as w

MGR, PLAYER_STATE, LOCAL_PLAYER = 0x290DE00, 0x2940648, 0x2918AF0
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


def snapshot(h, base):
    m = read(h, base + MGR, 0x60)
    if not m:
        return 'mgr unreadable'
    cur = struct.unpack_from('<Q', m, 0)[0]
    vt = struct.unpack_from('<Q', m, 8)[0]
    data = m[0x10:0x58]                        # gauge object bytes +8..+0x4f (payload offset = gauge offset - 6)
    cj = m[0x58]
    ps = read(h, base + PLAYER_STATE, 0x8c2) or b''
    ps_cj = ps[0x7e] if len(ps) > 0x7e else -1
    lvl = struct.unpack_from('<H', ps, 0x88)[0] if len(ps) > 0x8a else -1
    sync = struct.unpack_from('<H', ps, 0x15c)[0] if len(ps) > 0x15e else -1
    dirty = (ps[0x8c0], ps[0x8c1]) if len(ps) > 0x8c1 else None
    lp_raw = read(h, base + LOCAL_PLAYER, 8); lp = struct.unpack('<Q', lp_raw)[0] if lp_raw else 0
    chara_cj = (read(h, lp + 0x1a0 + 0x2a, 1) or b'\xff')[0] if lp else -1
    return ('mgr.ClassJobId=%d cur=%s vtRVA=%s gauge[8..]=%s | PlayerState cj=%d lvl=%d sync=%d dirty=%s | chara cj=%d'
            % (cj, '%#x' % cur if cur else 'null', '%#x' % (vt - base) if vt else '-', data[:0x18].hex(' '), ps_cj, lvl, sync, dirty, chara_cj))


def main():
    pid, seconds, every, out = int(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
    h = k.OpenProcess(0x0010 | 0x1000, False, pid)
    if not h:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        pbi = PBI(); assert nt.NtQueryInformationProcess(h, 0, ctypes.byref(pbi), ctypes.sizeof(pbi), None) == 0
        base = struct.unpack('<Q', read(h, pbi.peb + 0x10, 8))[0]
        t0 = time.time(); last = None
        with open(out, 'a', encoding='utf-8') as f:
            while time.time() - t0 < seconds:
                line = snapshot(h, base)
                if line != last:
                    f.write('%.3f %s\n' % (time.time(), line)); f.flush(); last = line
                time.sleep(every)
    finally:
        k.CloseHandle(h)


if __name__ == '__main__':
    main()
