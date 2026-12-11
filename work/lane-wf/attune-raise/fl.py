# fl.py <lo> <hi>: list .pdata functions in [lo,hi)
import sys
from d import *
lo, hi = int(sys.argv[1],16), int(sys.argv[2],16)
for b,e in functions():
    if lo <= b < hi: print('%x-%x (%d)' % (b,e,e-b))
