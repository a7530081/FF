import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _x import *
for a in sys.argv[1:]:
    r = int(a, 16)
    b = rd(r, 0x80)
    print('%x: %r' % (r, bytes(b).split(b'\0')[0][:120]))
