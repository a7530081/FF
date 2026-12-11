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
    for a in find_bytes(b'\xba'+struct.pack('<I',v)):
        f=func_of(a)
        sz = f[1]-f[0] if f else -1
        if 0 < sz < 0x100 or f is None:
            print(hex(v), hex(a), 'func', hex(f[0]) if f else None, hex(sz))
            print(dfunc(f[0], sz) if f else dfunc(a-0x20,0x50))
