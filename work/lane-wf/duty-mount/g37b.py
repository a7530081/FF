import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'lane-attune'))
from _pe import *
import collections
cnt = collections.Counter(); hits = []
for f in functions():
    ins = None
    b = rd(f[0], f[1] - f[0])
    if b.find(b'\x37\x00\x00\x00') < 0: continue
    ins = dis(f[0], f[1] - f[0])
    for k, i in enumerate(ins):
        if i.mnemonic == 'mov' and i.op_str in ('edx, 0x37', 'r8d, 0x37'):
            nxt = next((j for j in ins[k+1:k+6] if j.mnemonic == 'call'), None)
            t = nxt.op_str if nxt else None
            hits.append((i.address - IB, f[0], i.op_str, t)); cnt[t] += 1
print(cnt.most_common(12))
top = [t for t, n in cnt.most_common(40)]
for h in hits:
    if h[3] in ("0x1405e8800","0x14062d840","0x14062d880","0x140642840","0x140642280","0x1406420d0", None): print("%08x func %#x %s -> %s" % h)
for h in []:
    if any(a <= h[1] < b for a, b in ((0xb3e000, 0xba0000), (0x1880000, 0x18a0000), (0x5d0000, 0x5d6000), (0x16b0000, 0x16c0000))): print('%08x func %#x %s -> %s' % h)
