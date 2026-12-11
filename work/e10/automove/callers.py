# automove: direct call/jmp callers + data pointers (vtables) of given RVAs (read-only)
import sys, re, struct
sys.path.insert(0, r'D:\Download\remake\work\original-client-study')
from e2_pe import *
lo, hi = text_range(); t0 = rva2off(lo); seg = data[t0:t0 + TEXT.SizeOfRawData]
for a in sys.argv[1:]:
    t = int(a, 16); res = []
    for m in re.finditer(rb'[\xe8\xe9]', seg):
        o = m.start()
        if o + 5 > len(seg): break
        d = struct.unpack_from('<i', seg, o + 1)[0]
        if lo + o + 5 + d == t:
            f = func_of(lo + o)
            res.append((hex(lo + o), 'call' if seg[o] == 0xe8 else 'jmp', f and hex(f[0])))
    p = struct.pack('<Q', IB + t)
    ptrs = [hex(off2rva(m.start()) or 0) for m in re.finditer(re.escape(p), data)]
    print(a, res, 'ptrs', ptrs)
