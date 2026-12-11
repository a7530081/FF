import sys
sys.path.insert(0,"D:/Download/remake/work/lane-attune"); from _pe import *
base=int(sys.argv[1],16)
for i in range(int(sys.argv[2])):
    print(i, hex(u64(base+8*i)-IB))
