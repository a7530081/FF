# gscan.py: instructions loading imm 0x38 / 0x39 into edx/r8d within director code ranges, with the next call target
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'lane-attune'))
from _pe import *
import collections
cnt = collections.Counter(); hits = []
for f in functions():
    if not any(a <= f[0] < b for a, b in ((0xb3e000, 0xba0000), (0x1880000, 0x18a0000), (0x1660000, 0x1680000), (0x16b0000, 0x16c0000))): continue
    ins = dis(f[0], f[1] - f[0])
    for k, i in enumerate(ins):
        if i.mnemonic == 'mov' and i.op_str in ('edx, 0x38', 'r8d, 0x38', 'edx, 0x39', 'r8d, 0x39', 'ecx, 0x38', 'ecx, 0x39'):
            nxt = next((j for j in ins[k+1:k+8] if j.mnemonic == 'call'), None)
            hits.append((i.address - IB, i.op_str, nxt.op_str if nxt else None)); cnt[nxt.op_str if nxt else None] += 1
for h in hits: print('%08x %s -> %s' % h)
print(cnt.most_common(10))
