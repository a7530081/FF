# fld.py <hex off> [lo hi]: instructions with memory operand disp == off inside functions of the given rva range
import sys, os, struct
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'lane-attune'))
from _pe import *
off = int(sys.argv[1], 16); a = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0x1880000; b = int(sys.argv[3], 16) if len(sys.argv) > 3 else 0x18a0000
pat = struct.pack('<I', off)
for f in functions():
    if not (a <= f[0] < b): continue
    if rd(f[0], f[1] - f[0]).find(pat) < 0: continue
    for x in dis(f[0], f[1] - f[0]):
        if ('+ %#x]' % off) in x.op_str: print('%08x func %#x: %s %s' % (x.address - IB, f[0], x.mnemonic, x.op_str))
