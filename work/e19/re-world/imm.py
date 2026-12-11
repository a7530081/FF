import sys, os, struct
sys.path.insert(0, 'D:/Download/remake/work/lane-flight')
from _lf import *
from _lf import _seg
lo, seg = _seg()
def find_bytes(pat):
    res=[]; i=seg.find(pat)
    while i>=0:
        res.append(lo+i); i=seg.find(pat,i+1)
    return res
for v in [int(a,0) for a in sys.argv[1:]]:
    for reg,op in [('edx',b'\xba')]:
        for a in find_bytes(op+struct.pack('<I',v)):
            f=func_of(a)
            print(hex(v), reg, hex(a), 'func', hex(f[0]) if f else None)
            for ins in dis(a, 40, 3): print('    ', dline(ins))
