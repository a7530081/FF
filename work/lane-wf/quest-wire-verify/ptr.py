# ptr.py <rva>...: absolute 8-byte pointers to rva anywhere in the image (vtable slots), plus rel32 call/jmp/lea refs
import sys, struct, re
sys.path.insert(0,"D:/Download/remake/work/lane-attune"); from _pe import *
lo, hi = text_range(); o0 = rva2off(lo); blob = data[o0:o0+(hi-lo)]
for a in sys.argv[1:]:
    t = int(a, 16); pat = struct.pack('<Q', IB + t)
    i = data.find(pat); res = []
    while i >= 0:
        try: res.append(hex(off2rva(i)))
        except Exception: pass
        i = data.find(pat, i+1)
    leas = []
    for m in re.finditer(rb'[\x48\x4c]\x8d[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]', blob):
        if lo + m.start() + 7 + struct.unpack_from('<i', blob, m.start()+3)[0] == t: leas.append(hex(lo+m.start()))
    print(a, 'abs ptrs at', res, 'lea at', leas)
