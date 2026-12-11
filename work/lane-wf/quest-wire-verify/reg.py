# reg.py <rva>...: find lea reg,[rip+X] referencing a function rva in .text, then print nearby lea of strings (registration name)
import sys, struct, re
sys.path.insert(0,"D:/Download/remake/work/lane-attune"); from _pe import *
lo, hi = text_range()
o0 = rva2off(lo); blob = data[o0:o0+(hi-lo)]
def cstr(rva):
    try:
        b = rd(rva, 64).split(b'\0')[0]
        return b.decode('ascii') if b and all(32 <= c < 127 for c in b) else None
    except Exception: return None
for a in sys.argv[1:]:
    t = int(a, 16)
    print('====', a)
    for m in re.finditer(rb'[\x48\x4c]\x8d[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]', blob):
        p = m.start(); rel = struct.unpack_from('<i', blob, p+3)[0]
        if lo + p + 7 + rel == t:
            site = lo + p
            # scan +-0x30 for lea to strings
            names = []
            for q in range(max(0, p-0x30), p+0x30):
                if blob[q] in (0x48, 0x4c) and blob[q+1] == 0x8d and blob[q+2] in (0x05,0x0d,0x15,0x1d,0x25,0x2d,0x35,0x3d):
                    r2 = struct.unpack_from('<i', blob, q+3)[0]; s = cstr(lo+q+7+r2)
                    if s: names.append((hex(lo+q), s))
            print('  lea at %x' % site, names)
