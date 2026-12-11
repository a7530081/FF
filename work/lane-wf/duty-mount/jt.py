import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'lane-attune'))
from _pe import *
t = int(sys.argv[1], 16); n = int(sys.argv[2]); base = int(sys.argv[3], 16) if len(sys.argv) > 3 else 0
for k in range(n):
    print('%#x case %d (%#x) -> %08x' % (base + k, k, base + k, u32(t + 4 * k)))
