# Readers of PlayerState+0x31e (glasses bits, setter 0x9e6bd0, ACS 945): which index do they test?
import sys, re, struct
sys.path.insert(0, r'D:\Download\remake\work\lane-flight')
from _lf import *
sys.stdout.reconfigure(encoding='utf-8')
lo, hi = text_range(); t0 = rva2off(lo); seg = data[t0:t0 + TEXT.SizeOfRawData]
hits = []
for m in re.finditer(rb'\x1e\x03\x00\x00', seg):
    o = m.start(); a = lo + o
    for back in range(3, 8):
        for i in dis(a - back, 16):
            if i.address - IB <= a < i.address - IB + i.size and '0x31e]' in i.op_str:
                hits.append(i.address - IB)
            break
hits = sorted(set(hits))
print(len(hits), [hex(h) for h in hits[:40]])
for h in hits:
    f = func_of(h)
    if f and f[1] - f[0] < 0x200:
        print('==== fn', hex(f[0]), 'site', hex(h)); print(dfunc(f[0], f[1] - f[0]))
