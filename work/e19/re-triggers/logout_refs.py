import sys
sys.path.insert(0, r'D:\Download\remake\work\lane-flight')
from _lf import *
for st, fn, t, txt in ripscan([(0x293ec60, 0x293ec70), (0x293edd8, 0x293ede8)]):
    print('%x fn=%x -> %x  %s' % (st, fn, t, txt))
