import sys, os, struct
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'lane-attune'))
from _pe import *
r = secs['.rdata']; o = r.PointerToRawData; blob = data[o:o + r.SizeOfRawData]; lo, hi = text_range()
def islea(f):
    if not (lo <= f < hi): return False
    b = rd(f, 8); return b[:3] == b'\x48\x8d\x81' and b[7] == 0xc3
c = []
for p in range(0, len(blob) - 0x500, 8):
    q = struct.unpack_from('<4Q', blob, p + 0x40)
    if all(islea(x - IB) for x in (q[0], q[3])):
        # require many consecutive lea getters (UIModule has ~30)
        n = sum(1 for k in range(5, 40) if islea(struct.unpack_from('<Q', blob, p + 8 * k)[0] - IB))
        if n >= 20: c.append((r.VirtualAddress + p, n))
print([(hex(a), n) for a, n in c])
