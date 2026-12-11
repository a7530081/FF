# d.py <rva> [maxlen]: dump a function to out/<rva>.asm and print it
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _x import *
for a in sys.argv[1:]:
    if a.startswith('n='): continue
    r = int(a, 16)
    t = dfn(r, 0x4000)
    sv('%x.asm' % r, t)
    print('==== %x (%d lines) func %s' % (r, t.count('\n') + 1, tuple(hex(x) for x in (func_of(r) or ()))))
    print(t)
