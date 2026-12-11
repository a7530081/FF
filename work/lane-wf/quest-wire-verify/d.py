import sys, os
sys.path.insert(0, 'D:/Download/remake/work/lane-attune')
from _pe import *
if __name__ == '__main__':
    for a in sys.argv[1:]:
        r, _, n = a.partition(':')
        f = func_of(int(r, 16))
        print(f'==== {r}  func={tuple(hex(x) for x in (f or ()))}')
        print(dfunc(int(r, 16), int(n, 16), stop_ret=False) if n else dfn(int(r, 16)))
