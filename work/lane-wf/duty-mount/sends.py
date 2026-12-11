# sends.py: client send sites (e2_client.json) + their direct callers; prints those reachable (depth<=2) from an rva range given on argv
import sys, os, json, struct
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'lane-attune'))
from _pe import *
S = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'original-client-study', 'e2_client.json')))
lo, hi = text_range(); blob = rd(lo, hi - lo)
def callers(t):
    out = []
    for op in (b'\xe8', b'\xe9'):
        i = blob.find(op)
        while i >= 0:
            if i + 5 <= len(blob) and lo + i + 5 + struct.unpack_from('<i', blob, i + 1)[0] == t: out.append(lo + i)
            i = blob.find(op, i + 1)
    return out
a, b = int(sys.argv[1], 16), int(sys.argv[2], 16)
want = set(int(x) for x in sys.argv[3:])
for s in S:
    f = int(s['func'], 16)
    if want and s['opcode'] not in want and s['size'] not in want: continue
    c1 = callers(f)
    hit = [c for c in c1 if a <= c < b]
    if a <= f < b: hit.append(f)
    c2 = []
    if not hit and len(c1) <= 6:
        for c in c1:
            ff = func_of(c)
            if ff: c2 += [x for x in callers(ff[0]) if a <= x < b]
    if hit or c2 or want: print('op %d size %d send fn %#x callers %s via2 %s' % (s['opcode'], s['size'], f, [hex(x) for x in c1[:8]], [hex(x) for x in c2[:6]]))
