import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'lane-attune'))
from _pe import *
for a in sys.argv[1:]:
    c = int(a, 16); ins = dis(c - 0x40, 0x48)
    # resync: find a decode that ends exactly at c
    for st in range(c - 0x40, c - 0x20):
        l = dis(st, c + 5 - st)
        if l and l[-1].address - IB == c:
            adds = [i.op_str for i in l if i.mnemonic in ('add', 'lea') and ('r8' in i.op_str.split(',')[0])]
            print(hex(c), adds[-3:]); break
