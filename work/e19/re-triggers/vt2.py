import sys
sys.path.insert(0, r'D:\Download\remake\work\lane-flight')
from _lf import *
import struct
def q(r): return struct.unpack_from('<Q', data, rva2off(r))[0]
vt = 0x204c090
f = q(vt + 0x3d0) - IB
print('UIModule vt %x  vf[0x3d0] = %x' % (vt, f))
print(dfunc(f, 0x180))
