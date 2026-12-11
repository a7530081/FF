import sys, re
sys.path.insert(0, r'D:\Download\remake\work\lane-flight')
from _lf import *
import _lf
lo, seg = _lf._seg()
pats = [rb'\xc7\x44\x24.\xf7\x00\x00\x00', rb'\xc7\x84\x24....\xf7\x00\x00\x00', rb'\xc7\x45.\xf7\x00\x00\x00', rb'\xc7\x85....\xf7\x00\x00\x00', rb'\xc7\x40.\xf7\x00\x00\x00', rb'\xc7[\x00-\x07]\xf7\x00\x00\x00']
for p in pats:
    for m in re.finditer(p, seg, re.S):
        r = lo + m.start(); f = func_of(r)
        ctx = seg[m.start()-0x60:m.start()+0x60]
        has = b'\x88\x02\x00\x00' in ctx
        print('%x fn=%x size288=%s' % (r, f[0] if f else 0, has))
