# Scan .rdata for vtable-like runs (consecutive qwords into .text) of length >= MINLEN; print distinct targets at given slots.
# usage: vt_slots.py MINLEN SLOT [SLOT...]
import sys, os, struct, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from _lp import *
MINLEN = int(sys.argv[1]); SL = [int(x) for x in sys.argv[2:]]
lo, hi = text_range()
rs = secs['.rdata']; o = rs.PointerToRawData; n = rs.SizeOfRawData; va = rs.VirtualAddress
q = struct.unpack_from(f'<{n//8}Q', data, o)
runs = []; st = None
for i, v in enumerate(q + (0,)):
    ok = IB + lo <= v < IB + hi
    if ok and st is None: st = i
    if not ok and st is not None:
        if i - st >= MINLEN: runs.append((st, i - st))
        st = None
res = collections.defaultdict(list)
for st, ln in runs:
    vt = va + st*8
    print(f'vt {vt:x} len {ln} ' + ' '.join(f's{s}={q[st+s]-IB:x}' for s in SL if s < ln))
