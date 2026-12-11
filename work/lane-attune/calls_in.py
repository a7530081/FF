# calls_in.py <func_start> <func_end> : list every direct call/jmp target inside [start, end) (linear sweep, read only)
import sys
from _pe import *
s, e = int(sys.argv[1], 16), int(sys.argv[2], 16)
filt = [int(x, 16) for x in sys.argv[3:]]
for i in dis(s, e - s):
    if i.mnemonic in ('call', 'jmp') and i.op_str.startswith('0x'):
        t = int(i.op_str, 16) - IB
        if not filt or any(abs(t - f) < 0x200 for f in filt):
            print('%08x %s %08x' % (i.address - IB, i.mnemonic, t))
