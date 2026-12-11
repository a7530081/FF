import sys, os, struct
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'lane-attune'))
from _pe import *
import numpy as np
lo, hi = text_range(); blob = rd(lo, hi - lo)
a = np.frombuffer(blob, dtype=np.uint8)
for arg in sys.argv[1:]:
    t = int(arg, 16)
    # rel32 at position p (end of insn at p+4 or p+5/p+6/p+8 with imm): check p+4, p+5, p+6, p+8
    v = np.lib.stride_tricks.sliding_window_view(a, 4).copy().view('<i4').ravel()
    pos = np.arange(len(v), dtype=np.int64)
    for tail in (4, 5, 6, 8):
        idx = np.nonzero(pos + lo + tail + v == t)[0]
        for p in idx:
            r = lo + int(p); f = func_of(r)
            if not f: continue
            for x in dis(f[0], f[1] - f[0]):
                s = x.address - IB
                if s <= r < s + x.size:
                    print('%#x: %08x func %#x: %s %s' % (t, s, f[0], x.mnemonic, x.op_str)); break
