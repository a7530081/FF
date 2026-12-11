# lane-flight shared helpers (static, read-only). Reuses work/original-client-study/e2_pe.py over the exe copy
# work/original-client-study/ffxiv_dx11.exe (sha256 d0a0673b..., byte-identical to work/original-client-run/game/ffxiv_dx11.exe).
# Run with: work/original-client-study/venv/Scripts/python.exe -I -B work/lane-flight/<script>.py
import sys, os, re, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'original-client-study'))
from e2_pe import *  # noqa: F401,F403  (pe, IB, data, rd, u32, i32, dis, fmt, TEXT, text_range, func_of, rva2off)

RIP = re.compile(r'\[rip ([+-]) (0x[0-9a-f]+)\]')


def rip_target(ins):
    m = RIP.search(ins.op_str)
    if not m:
        return None
    d = int(m.group(2), 16) * (1 if m.group(1) == '+' else -1)
    return ins.address - IB + ins.size + d


def dline(i):
    s = f'{i.address-IB:08x}: {i.mnemonic} {i.op_str}'
    t = rip_target(i)
    if t is not None:
        s += f'    ; -> {t:x}'
    if i.mnemonic == 'call' and i.op_str.startswith('0x'):
        s += f'    ; call {int(i.op_str, 16) - IB:x}'
    return s


def dfunc(rva, n=0x600, stop_ret=False):
    out = []
    for i in dis(rva, n):
        out.append(dline(i))
        if stop_ret and i.mnemonic in ('ret', 'int3'):
            break
    return '\n'.join(out)


def dfn(rva, maxlen=0x3000):
    f = func_of(rva)
    if not f:
        return dfunc(rva, 0x200, stop_ret=True)
    return dfunc(f[0], min(f[1] - f[0], maxlen))


_SEG = {}


def _seg():
    if 's' not in _SEG:
        lo, _ = text_range()
        _SEG['lo'] = lo
        _SEG['s'] = data[rva2off(lo):rva2off(lo) + TEXT.SizeOfRawData]
    return _SEG['lo'], _SEG['s']


def ripscan(ranges):
    """All .text instructions with a rip-relative operand whose target lies in any [LO,HI)."""
    lo, seg = _seg()
    cands = set()
    for al in range(4):
        m = (len(seg) - al) // 4 * 4
        vals = struct.unpack_from(f'<{m//4}i', seg, al)
        for LO, HI in ranges:
            for k, v in enumerate(vals):
                t = lo + al + 4 * k + 4 + v
                if LO - 5 <= t < HI:
                    cands.add(lo + al + 4 * k)
    out, seen = [], set()
    for p in sorted(cands):
        for back in range(2, 9):
            st = p - back
            ins = dis(st, 16, 1)
            if not ins:
                continue
            ins = ins[0]
            if ins.size < back + 4:
                continue
            t = rip_target(ins)
            if t is None:
                continue
            if any(LO <= t < HI for LO, HI in ranges) and st not in seen:
                seen.add(st)
                f = func_of(st)
                out.append((st, f[0] if f else 0, t, f'{ins.mnemonic} {ins.op_str}'))
                break
    return out


def callers(target):
    """Direct E8 call sites to target in .text."""
    lo, seg = _seg()
    res = []
    for p in range(len(seg) - 5):
        if seg[p] == 0xE8:
            d = struct.unpack_from('<i', seg, p + 1)[0]
            if lo + p + 5 + d == target:
                res.append(lo + p)
    return res


def callers_many(targets):
    lo, seg = _seg()
    ts = set(targets)
    res = {t: [] for t in ts}
    import array
    for p in range(len(seg) - 5):
        if seg[p] == 0xE8 or seg[p] == 0xE9:
            d = struct.unpack_from('<i', seg, p + 1)[0]
            t = lo + p + 5 + d
            if t in ts:
                res[t].append((lo + p, 'call' if seg[p] == 0xE8 else 'jmp'))
    return res
