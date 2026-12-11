import sys, struct
sys.path.insert(0, r'D:\Download\remake\work\lane-flight')
from _lf import *
for t in range(1, 15):
    c = struct.unpack_from('<I', data, rva2off(0x898e3c + 4*(t-1)))[0]
    print('type %d -> %x' % (t, c))
c = struct.unpack_from('<I', data, rva2off(0x898e3c + 4*1))[0]
print(dfunc(c, 0x80))
