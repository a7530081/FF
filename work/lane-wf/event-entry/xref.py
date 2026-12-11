# xref.py: build/load a call xref (E8/E9 rel32 -> target) for .text once; pickle in this folder.
import os, struct, pickle, bisect
from _pe import *
HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, 'calls.pkl')
def load():
    if os.path.exists(P):
        return pickle.load(open(P, 'rb'))
    lo, hi = text_range(); o0 = rva2off(lo); blob = data[o0:o0 + (hi - lo)]
    fs = functions(); starts = set(x[0] for x in fs)
    m = {}
    for op in (0xe8, 0xe9):
        i = blob.find(bytes([op]))
        while i >= 0:
            if i + 5 <= len(blob):
                t = lo + i + 5 + struct.unpack_from('<i', blob, i + 1)[0]
                if lo <= t < hi and (t in starts or op == 0xe8 and (t & 0xf) == 0):
                    m.setdefault(t, []).append(lo + i)
            i = blob.find(bytes([op]), i + 1)
    pickle.dump(m, open(P, 'wb'))
    return m
if __name__ == '__main__':
    import sys
    m = load()
    for a in sys.argv[1:]:
        t = int(a, 16); c = m.get(t, [])
        print('==== %x: %d callers' % (t, len(c)))
        for r in c[:60]:
            f = func_of(r)
            print('  %08x func %s' % (r, hex(f[0]) if f else '?'))
