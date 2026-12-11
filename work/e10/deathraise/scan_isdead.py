# scratch: list vt[0x1c8] (IsDead: Mode == 2, per e8_findings) and Mode(+0x2354)==2 checks inside a code range
import sys
sys.path.insert(0, sys.argv[1])
from e2_pe import *
lo, hi = int(sys.argv[2], 16), int(sys.argv[3], 16)
for b, e in functions():
    if e < lo or b > hi: continue
    for i in md.disasm(rd(b, e - b), IB + b):
        s = i.op_str
        if (i.mnemonic == 'call' and '+ 0x1c8]' in s) or ('+ 0x2354]' in s and i.mnemonic == 'cmp'):
            print(f'{i.address-IB:08x} [{b:x}] {i.mnemonic} {s}')
