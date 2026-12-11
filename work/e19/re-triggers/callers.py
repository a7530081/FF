import sys, os, re, struct
sys.path.insert(0, r'D:\Download\remake\work\lane-flight')
from _lf import *
import _lf
def show_callers(t, ctx=0x30):
    cs = callers(t)
    print('### callers of %x: %d' % (t, len(cs)))
    for c in cs:
        f = func_of(c)
        print('== site %x in fn %x' % (c, f[0] if f else 0))
        for st in range(c-ctx, c-0x8):
            ins = dis(st, c-st+5)
            if ins and ins[-1].address - IB == c:
                for i in ins[-10:]: print('   ', dline(i))
                break
for a in sys.argv[1:]:
    show_callers(int(a,16))
