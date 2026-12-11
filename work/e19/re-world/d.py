import sys
sys.path.insert(0, 'D:/Download/remake/work/lane-flight')
from _lf import *
for a in sys.argv[1:]:
    a=int(a,16)
    f=func_of(a)
    print('=== func', hex(f[0]) if f else None, hex(f[1]-f[0]) if f else None)
    print(dfn(a, 0x1800))
