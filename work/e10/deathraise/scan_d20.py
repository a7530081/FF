# scratch: find byte stores to [reg+0xd20] (Character death-presentation state) in .text
import sys, re
sys.path.insert(0, sys.argv[1])
from e2_pe import *
lo, hi = text_range(); t0 = rva2off(lo); seg = data[t0:t0 + TEXT.SizeOfRawData]
for m in re.finditer(rb'\xc6[\x80-\x87]\x20\x0d\x00\x00(.)', seg, re.S):
    a = lo + m.start(); f = func_of(a)
    print(hex(a), 'imm', m.group(1)[0], 'func', hex(f[0]) if f else None)
for m in re.finditer(rb'\x88[\x80-\xbf]\x20\x0d\x00\x00', seg):
    a = lo + m.start(); f = func_of(a)
    print(hex(a), 'reg store', 'func', hex(f[0]) if f else None)
for m in re.finditer(rb'[\x40-\x4f]\x88[\x80-\xbf]\x20\x0d\x00\x00', seg):
    a = lo + m.start(); f = func_of(a)
    print(hex(a), 'rex reg store', 'func', hex(f[0]) if f else None)
