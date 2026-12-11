# x.py: own call xref (E8/E9 rel32) over .text; pickled here. usage: x.py <rva>...
import os, struct, pickle, sys
from _pe import *
HERE = os.path.dirname(os.path.abspath(__file__)); P = os.path.join(HERE, 'calls_own.pkl')
def load():
    if os.path.exists(P): return pickle.load(open(P, 'rb'))
    lo, hi = text_range(); o0 = rva2off(lo); blob = data[o0:o0 + (hi - lo)]
    m = {}
    for op in (0xe8, 0xe9):
        i = blob.find(bytes([op]))
        while i >= 0:
            if i + 5 <= len(blob):
                t = lo + i + 5 + struct.unpack_from('<i', blob, i + 1)[0]
                if lo <= t < hi: m.setdefault(t, []).append((lo + i, op))
            i = blob.find(bytes([op]), i + 1)
    pickle.dump(m, open(P, 'wb')); return m
if __name__ == '__main__':
    m = load()
    for a in sys.argv[1:]:
        t = int(a, 16); h = m.get(t, [])
        print('==== %x: %d' % (t, len(h)))
        for r, op in h:
            f = func_of(r); print('  %08x %s func %s' % (r, 'call' if op == 0xe8 else 'jmp', tuple(hex(x) for x in (f or ()))))
