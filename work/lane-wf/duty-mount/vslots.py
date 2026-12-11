import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'lane-attune'))
from _pe import *
vt = int(sys.argv[1], 16); a = int(sys.argv[2], 16); b = int(sys.argv[3], 16)
for s in range(a, b, 8):
    f = u64(vt + s) - IB
    ins = dis(f, 24, 3)
    print('+%#x -> %08x : %s' % (s, f, ' ; '.join('%s %s' % (i.mnemonic, i.op_str) for i in ins)))
