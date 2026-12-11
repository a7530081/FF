# vt.py <fn rva> ... : every 8-byte-aligned .rdata slot holding the function pointer; tries to find the vtable start (preceded by a non-.text qword)
import sys, os, struct
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'lane-attune'))
from _pe import *
r = secs['.rdata']; o = r.PointerToRawData; blob = data[o:o + r.SizeOfRawData]; lo, hi = text_range()
def vstart(p):
    q = p
    while q >= 8:
        v = struct.unpack_from('<Q', blob, q - 8)[0] - IB
        if not (lo <= v < hi): break
        q -= 8
    return q
def find(fn):
    t = struct.pack('<Q', IB + fn); p = blob.find(t); out = []
    while p >= 0:
        if p % 8 == 0:
            s = vstart(p); out.append((r.VirtualAddress + s, (p - s) // 8))
        p = blob.find(t, p + 1)
    return out
def slot(vt, n): return u64(vt + 8 * n) - IB
if __name__ == '__main__':
    for a in sys.argv[1:]:
        print(a, [(hex(v), hex(s * 8)) for v, s in find(int(a, 16))])
