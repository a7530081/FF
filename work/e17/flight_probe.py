# E17 measurements 1-7 (work/lane-flight/proposal.md): READ-ONLY memory probe of flight / dive / pillion state in a running game copy.
# No writes, no input, no injection: OpenProcess(PROCESS_VM_READ | PROCESS_QUERY_LIMITED_INFORMATION) + ReadProcessMemory only (as
# work/e10/automove/move_probe.py and work/original-client-run/e8_status_probe.py). Writes one line whenever a logged value changes.
# NEVER RUN BY E17 (no display). Started by run_e3.ps1 -FlightProbe (work/e16/live-batch.ps1 runs f1..f7).
# usage: python -I -B flight_probe.py <pid> <seconds> <interval> <outfile>
#        python -I -B flight_probe.py --self-check          (offline: decoders on synthetic bytes; touches no process)
#
# Addresses (image-relative, TC 7.3 exe sha256 d0a0673b..., MEASURED-STATIC; sources work/lane-flight/findings.md and work/e17/s_*.txt):
#   PlayerState            0x2940648  (+0x5e9 = 0x2940c31 'can fly here' byte set by SetCanFly 0x9e46a0; +0x5d1.. comp-flag sets 1-8,
#                                      +0x5d2.. sets 9-32 (PlayerSetup 0xa2 / 0x99c copy), +0x599 56 B aether-current bits)
#   UIState                0x293fc10  (+0x19e2c unlock links, LSB-first: 0xa4c310 test, work/e17/s_uistate.txt; link 340 = dive)
#   QuestManager complete  0x295a0e0+0x2e0 (MSB-first bit (row-0x10000), tester 0xc6c500; 66060 -> bit 524)
#   Conditions             0x295b890  bool[104]; 77 InFlight, 80 Swimming?, 81 Diving
#   LocalPlayer            [0x2918af0]
#   Character table        0x2723860+0x50: 100 pointers, entity id at +0x78 (lookup 0x998b40, work/e17/s_lookup.py)
#   Character fields       +0x88 pillion driver id (AC 89, 0xa335e0), +0x618 flags (0x20 swimming), +0x678 mount row (mounted != 0),
#                          +0x1cd2 bit0 (HasExtraSeats 0xa333a0), +0x22e8 (CreateAndSetupMount 0x866880 gate), +0x2354 mode, +0x2355 mode param
#   Pillion seat table     0x29444e8: +4 pending u32[7], +0x20 active u32[7] (AC/ACS 400/401, 0xa33190 / 0xa33350 / 0xa331b0)
import ctypes, struct, sys, time

PLAYER_STATE = 0x2940648
CAN_FLY = PLAYER_STATE + 0x5e9
COMP_1_8 = PLAYER_STATE + 0x5d1
COMP_9_32 = PLAYER_STATE + 0x5d2
AETHER_CURRENTS = PLAYER_STATE + 0x599
UI_STATE = 0x293fc10
UNLOCK_LINKS = UI_STATE + 0x19e2c
QUEST_COMPLETE = 0x295a0e0 + 0x2e0
CONDITIONS = 0x295B890
LOCAL_PLAYER = 0x2918AF0
CHARA_TABLE = 0x2723860 + 0x50
SEAT_TABLE = 0x29444E8
CHARA_FIELDS = (('drv+88', 0x88, 'I'), ('flags+618', 0x618, 'I'), ('mount+678', 0x678, 'I'), ('seats+1cd2', 0x1cd2, 'B'),
                ('gate+22e8', 0x22e8, 'Q'), ('mode+2354', 0x2354, 'B'), ('param+2355', 0x2355, 'B'))
COND_IDS = (4, 32, 47, 77, 80, 81)


def bit_lsb(buf, i):
    return bool(buf[i >> 3] & (1 << (i & 7)))


def bit_msb(buf, i):
    return bool(buf[i >> 3] & (0x80 >> (i & 7)))


def decode_static(ps_5d1_4, currents56, unlock92, quest_bytes, cond104):
    """Pure decoder (used by the self-check): comp sets, current count, link 340, quest 66060, conditions."""
    sets = [s for s in range(1, 33) if (bit_lsb(ps_5d1_4[0:1], s - 1) if s <= 8 else bit_lsb(ps_5d1_4[1:4], s - 9))]
    return {'compSets': sets, 'currents': sum(bin(b).count('1') for b in currents56), 'current2818308': bit_lsb(currents56, 260),
            'link340': bit_lsb(unlock92, 340), 'q66060': bit_msb(quest_bytes, 66060 - 0x10000),
            'cond': {c: cond104[c] for c in COND_IDS}}


def self_check():
    ps = bytes([0, 0, 0x04, 0]); cur = bytearray(56); cur[260 >> 3] |= 1 << (260 & 7)
    ul = bytearray(92); ul[42] = 0x10; q = bytearray(100); q[524 >> 3] = 0x80 >> (524 & 7); c = bytearray(104); c[77] = 1
    d = decode_static(ps, bytes(cur), bytes(ul), bytes(q), bytes(c))
    assert d['compSets'] == [19] and d['current2818308'] and d['currents'] == 1 and d['link340'] and d['q66060'] and d['cond'][77] == 1, d
    print('flight_probe self-check ok', d)


def main():
    from ctypes import wintypes as w
    k = ctypes.WinDLL('kernel32', use_last_error=True); nt = ctypes.WinDLL('ntdll')

    class PBI(ctypes.Structure):
        _fields_ = [('es', ctypes.c_void_p), ('peb', ctypes.c_void_p), ('am', ctypes.c_void_p), ('bp', ctypes.c_void_p), ('upid', ctypes.c_void_p), ('ipid', ctypes.c_void_p)]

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

    def chara(h, p):
        return {name: u(h, p + off, f) for name, off, f in CHARA_FIELDS}

    def snapshot(h, b):
        s = {'canFly+5e9': u(h, b + CAN_FLY, 'B')}
        ps = read(h, b + COMP_1_8, 4); cur = read(h, b + AETHER_CURRENTS, 56); ul = read(h, b + UNLOCK_LINKS, 92)
        q = read(h, b + QUEST_COMPLETE, 100); cond = read(h, b + CONDITIONS, 104)
        if ps and cur and ul and q and cond:
            s.update(decode_static(ps, cur, ul, q, cond))
        lp = u(h, b + LOCAL_PLAYER, 'Q')
        s['lp'] = hex(lp) if lp else None
        if lp:
            s['me'] = dict(chara(h, lp), id=u(h, lp + 0x78, 'I'))
        others = []
        for i in range(100):
            p = u(h, b + CHARA_TABLE + 8 * i, 'Q')
            if p and p != lp:
                c = chara(h, p); c['id'] = u(h, p + 0x78, 'I')
                if c.get('mode+2354') not in (None, 0, 1) or c.get('mount+678') or c.get('drv+88') not in (None, 0, 0xE0000000) or c.get('gate+22e8'):
                    others.append(c)
                elif c['id'] and (c['id'] >> 28) == 4:
                    others.append({'id': c['id'], 'mode+2354': c.get('mode+2354'), 'gate+22e8': c.get('gate+22e8')})   # server-spawned (companions)
        s['charas'] = others
        st = read(h, b + SEAT_TABLE, 0x3c)
        if st:
            s['seatPending'] = ['%#x' % v for v in struct.unpack_from('<7I', st, 4)]
            s['seatActive'] = ['%#x' % v for v in struct.unpack_from('<7I', st, 0x20)]
        return s

    pid, seconds, every, out = int(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
    h = k.OpenProcess(0x0010 | 0x1000, False, pid)        # PROCESS_VM_READ | PROCESS_QUERY_LIMITED_INFORMATION only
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
                d = s if not last else {key: v for key, v in s.items() if last.get(key, object()) != v}
                if d:
                    f.write('%.3f %s%s\n' % (time.time(), '' if last else 'FULL ', d)); f.flush()
                last = s
                time.sleep(every)
    finally:
        k.CloseHandle(h)


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--self-check':
        self_check()
    else:
        main()
