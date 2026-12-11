import sys, re, struct
sys.path.insert(0, r'D:\Download\remake\work\lane-flight')
from _lf import *
import _lf
lo, seg = _lf._seg()
for m in re.finditer(rb'[\x48\x49\x4c\x4d]\x89[\x80-\xbf]\x68\x2b\x00\x00', seg):
    r = lo + m.start()
    print('== %x' % r)
    for st in range(r-0x40, r-0x20):
        ins = dis(st, r-st+7)
        if ins and ins[-1].address-IB == r:
            for i in ins[-12:]: print('  ', dline(i))
            break
