import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _x import *
ts = [int(a, 16) for a in sys.argv[1:]]
res = callers_many(ts)
for t in ts:
    print('==== %x: %d' % (t, len(res[t])))
    for r in res[t]:
        r = r[0] if isinstance(r, tuple) else r
        f = func_of(r)
        print('   %x  func %s' % (r, hex(f[0]) if f else '?'))
