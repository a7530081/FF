import sys
sys.path.insert(0,"D:/Download/remake/work/lane-attune"); from _pe import *
base = int(sys.argv[1],16)
for s in sys.argv[2:]:
    print(s, hex(u64(base+int(s,16))-IB))
