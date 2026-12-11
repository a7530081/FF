# q.py <rva>... : find absolute qword pointers (IB+rva) in the image (vtable slots); read-only
import sys, os, struct
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'lane-attune'))
from _pe import *
for a in sys.argv[1:]:
    t = struct.pack('<Q', IB + int(a, 16)); i = data.find(t); hits = []
    while i >= 0:
        hits.append(off2rva(i)); i = data.find(t, i + 1)
    print('==== %s: %d' % (a, len(hits)), ' '.join(hex(h) for h in hits[:40] if h))
