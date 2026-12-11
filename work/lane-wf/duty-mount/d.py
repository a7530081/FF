# d.py <rva>[:len] ... : disassemble whole function containing rva (or len bytes) from the run exe copy (read-only)
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'lane-attune'))
from _pe import *
if __name__ == '__main__':
    for a in sys.argv[1:]:
        r, _, n = a.partition(':')
        f = func_of(int(r, 16))
        print(f'==== {r}  func={tuple(hex(x) for x in (f or ()))}')
        print(dfunc(int(r, 16), int(n, 16), stop_ret=False) if n else dfn(int(r, 16)))
