# vcall.py <disp_hex> <lo> <hi>: sites 'call qword ptr [reg+disp32]' in [lo,hi)
import sys, struct, re
sys.path.insert(0,"D:/Download/remake/work/lane-attune"); from _pe import *
disp = int(sys.argv[1],16); lo=int(sys.argv[2],16); hi=int(sys.argv[3],16)
blob = rd(lo, hi-lo)
for m in re.finditer(rb'(?:[\x41\x49])?\xff[\x90-\x97]' + re.escape(struct.pack('<i', disp)), blob):
    print(hex(lo+m.start()), func_of(lo+m.start()) and hex(func_of(lo+m.start())[0]))
