import sys, struct, re
sys.path.insert(0,"D:/Download/remake/work/lane-attune"); from _pe import *
disp = int(sys.argv[1],16); lo,hi = text_range()
blob = rd(lo, hi-lo)
n=0
for m in re.finditer(rb'\xff[\xa0-\xa7\x90-\x97]' + re.escape(struct.pack('<i', disp)), blob):
    a = lo+m.start()
    if 0xb30000 <= a < 0xb80000 or 0x16a0000 <= a < 0x16e0000 or 0xc60000 <= a < 0xc80000:
        print(hex(a), 'jmp' if blob[m.start()+1] >= 0xa0 else 'call', func_of(a) and hex(func_of(a)[0]))
