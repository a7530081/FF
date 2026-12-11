import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'lane-attune'))
from _pe import *
t = 0x1893e77 + 7 + 0x934c22
print('table %#x' % t)
for row in range(6):
    print(row, [u32(t + 4 * (row * 0x15 + k)) for k in range(0x15)])
