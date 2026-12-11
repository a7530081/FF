# callers.py <rva> [...]: every E8/E9 rel32 call/jmp in .text that targets the rva (read-only scan of the run exe copy)
import sys, struct
import sys; sys.path.insert(0,"D:/Download/remake/work/lane-attune"); from _pe import *
lo, hi = text_range()
o0 = rva2off(lo); blob = data[o0:o0 + (hi - lo)]
for a in sys.argv[1:]:
    t = int(a, 16); hits = []
    i = blob.find(b'\xe8')
    for op in (b'\xe8', b'\xe9'):
        i = blob.find(op)
        while i >= 0:
            if i + 5 <= len(blob):
                rel = struct.unpack_from('<i', blob, i + 1)[0]
                if lo + i + 5 + rel == t:
                    f = func_of(lo + i)
                    hits.append((lo + i, op, f))
            i = blob.find(op, i + 1)
    print('==== %x: %d' % (t, len(hits)))
    for r, op, f in hits:
        print('  %08x %s func %s' % (r, 'call' if op == b'\xe8' else 'jmp', tuple(hex(x) for x in (f or ()))))
