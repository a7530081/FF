# automove follow-up: READ-ONLY memory probe of the local player's movement gates in a running game copy.
# No writes, no input, no injection. Opens the process with PROCESS_VM_READ | PROCESS_QUERY_INFORMATION only and uses
# ReadProcessMemory only. Writes one line to <outfile> whenever any logged value changes.
# usage: python -I -B move_probe.py <pid> <seconds> <interval> <outfile>
#
# Field sources (static analysis 2026-12-06 of work/original-client-study/ffxiv_dx11.exe, see findings.txt "FOLLOW-UP"):
#   walk-allowed 0x1718180 / turn-allowed 0x1718310 / RMIWalk 0x1715060 read everything below (MEASURED offsets).
#   Permission rows (TC sheet Permission, rows 0x62 walk, 0x63 turn, 0x60 both; MEASURED from the local exd, see
#   permission_rows.txt): a condition index i blocks when Conditions[i]==1 and Permission[row][i]==0.
import ctypes, struct, sys, time
from ctypes import wintypes as w

PROCESS_VM_READ = 0x0010
PROCESS_QUERY_INFORMATION = 0x0400

CONDITIONS = 0x295B890          # bool[104]
MC = 0x2918510                  # MoveControllerSubMemberForMine (Control+0x70c0)
MOVE_STATE = 0x2918500          # Control+0x70b0, arg of 0x171f7f0 / 0x171f8b0
LOCAL_PLAYER = 0x2918AF0        # GameObject*
MOVER = 0x2918530               # [MC+0x20] = Character+0x1f0
ACTION_MANAGER = 0x2722D30
ZONE_STATE = 0x2722A40
MOVE_LOCK_FLAG = 0x272941C      # byte, AC category 61 (p1!=0,p2==0) -> 1; blocks Permission row 0x62 only
MOVE_LOCK_TIME = 0x2729420      # float, AC category 61 (p1!=0,p2!=0) -> p2; nonzero blocks Permission row 0x62 only
FLAGS_290E5A3 = 0x290E5A3       # bit 4 + 0x5d4980 -> condition 86 ignored
INPUT_MODE_PTR = 0x29191C8      # [[ptr]+0x40]: +0,+8==3,+0x184 -> 0x6bdee0 (with key 0xc1 held) blocks walk+turn

# Permission rows read from the local TC sheet (permission_rows.txt); indices whose value is 0.
DENY_WALK_98 = {2, 5, 6, 7, 8, 10, 13, 16, 25, 28, 32, 33, 35, 38, 40, 41, 42, 43, 45, 49, 50, 51, 52, 58, 60, 61, 62,
                65, 71, 72, 78, 86, 87, 88, 95, 101}
DENY_TURN_99 = DENY_WALK_98 - {72, 88}
DENY_BOTH_96 = {2, 12, 16, 25, 35, 38, 45, 51, 52, 53, 60, 61, 63, 70, 73, 86, 95, 101}

k = ctypes.WinDLL('kernel32', use_last_error=True); nt = ctypes.WinDLL('ntdll')


class PBI(ctypes.Structure):
    _fields_ = [('es', ctypes.c_void_p), ('peb', ctypes.c_void_p), ('am', ctypes.c_void_p), ('bp', ctypes.c_void_p),
                ('upid', ctypes.c_void_p), ('ipid', ctypes.c_void_p)]


k.OpenProcess.restype = w.HANDLE; k.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
k.ReadProcessMemory.argtypes = [w.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k.CloseHandle.argtypes = [w.HANDLE]
nt.NtQueryInformationProcess.argtypes = [w.HANDLE, ctypes.c_ulong, ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p]


def read(h, addr, n):
    if not addr:
        return None
    buf = ctypes.create_string_buffer(n); got = ctypes.c_size_t()
    if not k.ReadProcessMemory(h, ctypes.c_void_p(addr), buf, n, ctypes.byref(got)) or got.value != n:
        return None
    return buf.raw


def u(h, addr, fmt):
    raw = read(h, addr, struct.calcsize(fmt))
    return struct.unpack('<' + fmt, raw)[0] if raw else None


def r2(v, nd=2):
    return None if v is None else round(v, nd)


def snapshot(h, b):
    s = {}
    cond = read(h, b + CONDITIONS, 104)
    on = [i for i, c in enumerate(cond) if c] if cond else None
    s['cond'] = on
    if on is not None:
        st = set(on)
        s['deny_walk98'] = sorted(st & DENY_WALK_98)
        s['deny_turn99'] = sorted(st & DENY_TURN_99)
        s['deny_both96'] = sorted(st & DENY_BOTH_96)
    mc = read(h, b + MC, 0x130)
    if mc:
        for off in (0x3c, 0x3d, 0x3e, 0x3f, 0x40, 0x101, 0x104, 0x121, 0x122, 0x123, 0x126, 0x128, 0x12a):
            s['mc+%x' % off] = mc[off]
        s['mc+110'] = struct.unpack_from('<I', mc, 0x110)[0]
        s['in_fwd+114'] = r2(struct.unpack_from('<f', mc, 0x114)[0])
        s['in_side+118'] = r2(struct.unpack_from('<f', mc, 0x118)[0])
        s['mc_dest+80'] = tuple(r2(v, 1) for v in struct.unpack_from('<3f', mc, 0x80))
    s['ms+57c'] = u(h, b + MOVE_STATE + 0x57c, 'I')
    s['ms+588'] = u(h, b + MOVE_STATE + 0x588, 'B')
    s['mode_2918a81'] = u(h, b + 0x2918A81, 'B')
    s['b_2918a87'] = u(h, b + 0x2918A87, 'B')
    s['ctl_7684_2918ad4'] = u(h, b + 0x2918AD4, 'B')
    s['b_2918611'] = u(h, b + 0x2918611, 'B')
    s['f_2918644'] = r2(u(h, b + 0x2918644, 'f'))
    s['lock61_flag'] = u(h, b + MOVE_LOCK_FLAG, 'B')
    s['lock61_time'] = r2(u(h, b + MOVE_LOCK_TIME, 'f'))
    s['d_2729424'] = u(h, b + 0x2729424, 'I')
    s['b_290e5a3'] = u(h, b + FLAGS_290E5A3, 'B')
    s['zone_state'] = u(h, b + ZONE_STATE, 'I')
    am = read(h, b + ACTION_MANAGER, 0xb0)
    if am:
        s['am_animlock+8'] = r2(struct.unpack_from('<f', am, 8)[0])
        s['am+24'] = struct.unpack_from('<I', am, 0x24)[0]
        s['am_queued+68'] = am[0x68]
        s['am+6c'] = struct.unpack_from('<I', am, 0x6c)[0]
        s['am+70'] = struct.unpack_from('<I', am, 0x70)[0]
        s['am+90'] = struct.unpack_from('<I', am, 0x90)[0]
        s['am+a8'] = am[0xa8]
    p = u(h, b + INPUT_MODE_PTR, 'Q')
    q = u(h, p + 0x40, 'Q') if p else None
    if q:
        s['im+0'] = u(h, q, 'I'); s['im+8'] = u(h, q + 8, 'I'); s['im+184'] = u(h, q + 0x184, 'B'); s['im+c0'] = u(h, q + 0xc0, 'I')
    else:
        s['im'] = None
    lp = u(h, b + LOCAL_PLAYER, 'Q')
    s['lp'] = hex(lp) if lp else None
    if lp:
        pos = read(h, lp + 0xb0, 0x14)
        if pos:
            x, y, z = struct.unpack_from('<3f', pos, 0); rot = struct.unpack_from('<f', pos, 0x10)[0]
            s['pos'] = (r2(x, 1), r2(y, 1), r2(z, 1)); s['rot'] = r2(rot)
        s['go+634'] = u(h, lp + 0x634, 'H')
        s['go+d02'] = u(h, lp + 0xd02, 'H')
    mv = u(h, b + MOVER, 'Q')
    s['mover'] = hex(mv) if mv else None
    if mv:
        m = read(h, mv, 0x430)
        if m:
            s['mv+d0'] = struct.unpack_from('<I', m, 0xd0)[0]
            for off in (0x101, 0x1fc, 0x1fd, 0x1fe, 0x1ff, 0x200, 0x2c6, 0x3f0, 0x429):
                s['mv+%x' % off] = m[off]
            s['mv+40c'] = struct.unpack_from('<I', m, 0x40c)[0]
            s['mv_go_ok'] = struct.unpack_from('<Q', m, 0x3e0)[0] == lp
            p398 = struct.unpack_from('<Q', m, 0x398)[0]
            s['mv[398]'] = u(h, p398, 'I') if p398 else None
    return s


def main():
    pid, seconds, every, out = int(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
    h = k.OpenProcess(PROCESS_VM_READ | PROCESS_QUERY_INFORMATION, False, pid)   # read-only access, never writes
    if not h:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        pbi = PBI(); assert nt.NtQueryInformationProcess(h, 0, ctypes.byref(pbi), ctypes.sizeof(pbi), None) == 0
        base = struct.unpack('<Q', read(h, pbi.peb + 0x10, 8))[0]
        t0 = time.time(); last = {}
        with open(out, 'a', encoding='utf-8') as f:
            f.write('%.3f start pid=%d base=%#x\n' % (time.time(), pid, base)); f.flush()
            while time.time() - t0 < seconds:
                s = snapshot(h, base)
                if not last:
                    f.write('%.3f FULL %s\n' % (time.time(), s))
                else:
                    d = {key: v for key, v in s.items() if last.get(key, object()) != v}
                    if d:
                        f.write('%.3f %s\n' % (time.time(), d))
                f.flush(); last = s
                time.sleep(every)
    finally:
        k.CloseHandle(h)


if __name__ == '__main__':
    main()
