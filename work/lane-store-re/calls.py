# find call/jmp sites to a target RVA (direct rel32 or via rip-indirect slot)
import sys, os, struct, re
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'original-client-study'))
from e2_pe import *
lo, hi = text_range(); t0 = rva2off(lo); seg = data[t0:t0 + TEXT.SizeOfRawData]
def callers(t):
    out = []
    for m in re.finditer(rb'[\xe8\xe9]', seg):
        o = m.start()
        if o + 5 > len(seg): continue
        d = struct.unpack_from('<i', seg, o + 1)[0]
        if lo + o + 5 + d == t: out.append((lo + o, 'call' if seg[o] == 0xe8 else 'jmp'))
    for m in re.finditer(rb'\xff[\x15\x25]', seg):
        o = m.start(); d = struct.unpack_from('<i', seg, o + 2)[0]
        if lo + o + 6 + d == t: out.append((lo + o, 'icall'))
    for m in re.finditer(rb'[\x48\x4c]\x8b[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]', seg):
        o = m.start(); d = struct.unpack_from('<i', seg, o + 3)[0]
        if lo + o + 7 + d == t: out.append((lo + o, 'movslot'))
    return out
if __name__ == '__main__':
    for a in sys.argv[1:]:
        t = int(a, 16)
        for s, k in callers(t):
            f = func_of(s); print(a, k, hex(s), 'fn', f and hex(f[0]))
