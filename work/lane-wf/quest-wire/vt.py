# vt.py find <fn>... : .rdata slots holding fn ; vt.py dump <vtable> <slotoff>...
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _x import *
lo, hi = text_range()
rdata = [s for s in pe.sections if s.Name.startswith(b'.rdata')][0]
base = rdata.VirtualAddress; raw = data[rdata.PointerToRawData: rdata.PointerToRawData + rdata.SizeOfRawData]
def q(r): return struct.unpack('<Q', rd(r, 8))[0]
def is_code(v): return lo <= v - IB < hi
if sys.argv[1] == 'find':
    for a in sys.argv[2:]:
        t = int(a, 16) + IB; pat = struct.pack('<Q', t)
        i = raw.find(pat)
        while i >= 0:
            if i % 8 == 0:
                h = base + i; st = h
                while is_code(q(st - 8)): st -= 8
                print('%x at %x  vtable-run-start %x slot +%#x' % (t - IB, h, st, h - st))
            i = raw.find(pat, i + 1)
else:
    v = int(sys.argv[2], 16)
    for o in sys.argv[3:]:
        o = int(o, 16); print('[%x+%#x] = %x' % (v, o, q(v + o) - IB))
