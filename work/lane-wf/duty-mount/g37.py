# functions that reference GameMain+0x40f0/0x4114 (CurrentContentFinderCondition row/id); flags those that also load imm 0x37
import sys, os, struct
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'lane-attune'))
from _pe import *
lo, hi = text_range(); o0 = rva2off(lo); blob = data[o0:o0 + (hi - lo)]
seen = {}
for pat, nm in ((struct.pack('<I', 0x4114), '4114'), (struct.pack('<I', 0x40f0), '40f0')):
    i = blob.find(pat)
    while i >= 0:
        f = func_of(lo + i)
        if f: seen.setdefault(f, set()).add(nm)
        i = blob.find(pat, i + 1)
for f, s in sorted(seen.items()):
    ins = dis(f[0], f[1] - f[0]); out = []
    for x in ins:
        if '0x4114]' in x.op_str or '0x40f0]' in x.op_str: out.append('%08x %s %s' % (x.address - IB, x.mnemonic, x.op_str))
    has37 = any(x.mnemonic == 'mov' and x.op_str.endswith(', 0x37') for x in ins)
    if out: print(hex(f[0]), 'imm37' if has37 else '', out[:6])
