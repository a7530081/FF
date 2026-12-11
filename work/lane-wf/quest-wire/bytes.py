import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _x import *
for a in sys.argv[1:]:
    r, n = a.split(':'); r = int(r, 16); n = int(n, 16)
    print('%x: %s' % (r, bytes(rd(r, n)).hex(' ')))
