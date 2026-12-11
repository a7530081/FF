import sys, re, struct
sys.path.insert(0, r'D:\Download\remake\work\lane-flight')
from _lf import *
import _lf
lo, seg = _lf._seg()
hits = [m.start() for m in re.finditer(rb'\xe8....\x44\x6b\xc3', seg, re.S)]
tg = set()
for h in hits:
    d = struct.unpack_from('<i', seg, h+1)[0]; t = lo + h + 5 + d
    tg.add(t); print('site %x -> %x' % (lo+h, t))
for t in tg:
    print('=== GetServerTime candidate %x' % t)
    print(dfunc(t, 0x60))
