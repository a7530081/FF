# Generic: dump functions (pdata bounds, capped) given as hex RVAs on the command line into s4_<rva>.asm
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _w import *
cap = 0x500
for a in sys.argv[1:]:
    if a.startswith('cap='):
        cap = int(a[4:], 16); continue
    r = int(a, 16)
    txt = dfn(r, cap)
    open(os.path.join(HERE, f'asm_{r:x}.asm'), 'w').write(txt + '\n')
    print(f'===== {r:x} ({len(txt.splitlines())} lines)')
    print(txt)
