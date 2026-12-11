# lane-quest-wire shared helpers (static, read-only). Reuses work/lane-instance-wire/_w.py -> lane-flight/_lf.py -> original-client-study/e2_pe.py
# (exe copy sha256 D0A0673B..., byte-identical to work/original-client-run/game/ffxiv_dx11.exe).
# Run: work/original-client-study/venv/Scripts/python.exe -I -B work/lane-quest-wire/<script>.py
import sys, os, re, struct, json
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, '..', 'lane-instance-wire'))
from _w import *  # noqa
from _lf import _seg  # noqa
HERE = _HERE
OUT = os.path.join(HERE, 'out'); os.makedirs(OUT, exist_ok=True)

def save(name, text):
    open(os.path.join(OUT, name), 'w', encoding='utf-8').write(text)

def dump(rva, name=None, maxlen=0x3000):
    t = dfn(rva, maxlen)
    if name:
        save(name, t)
    return t

def find_imm_stores(val, width='qword'):
    """All .text 'mov <width> ptr [...], val' instructions (byte-pattern prefilter + disasm confirm)."""
    lo, seg = _seg()
    pat = struct.pack('<I', val)
    res = []
    for m in re.finditer(re.escape(pat), seg):
        p = lo + m.start()
        for back in range(3, 10):
            ins = dis(p - back, 16, 1)
            if not ins: continue
            i = ins[0]
            if i.address - IB + i.size == p + 4 and i.mnemonic == 'mov' and i.op_str.startswith(width) and i.op_str.endswith(hex(val)):
                res.append(i.address - IB); break
    return res
