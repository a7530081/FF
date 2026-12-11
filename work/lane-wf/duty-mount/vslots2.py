import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'lane-attune'))
from _pe import *
c = int(sys.argv[1], 16); a = int(sys.argv[2]); b = int(sys.argv[3])
for k in range(a, b):
    s = c + 8 * k; f = u64(s) - IB
    ins = dis(f, 24, 3) if 0 < f < 0x2000000 else []
    print('%08x (%+d) -> %08x : %s' % (s, k, f, ' ; '.join('%s %s' % (i.mnemonic, i.op_str) for i in ins)))
