import sys, re
sys.path.insert(0, r'D:\Download\remake\work\lane-flight')
from _lf import *
import _lf
lo, seg = _lf._seg()
for m in re.finditer(rb'[\x40-\x4f]?\x89[\x80-\xbf]\x54\x0b\x00\x00', seg):
    r = lo + m.start(); f = func_of(r)
    print('== %x fn=%x' % (r, f[0] if f else 0))
    for st in range(r-0x50, r-0x30):
        ins = dis(st, r-st+8)
        if ins and any(i.address-IB == r for i in ins):
            for i in ins:
                if i.address-IB > r: break
                if i.address-IB >= r-0x40: print('   ', dline(i))
            break
