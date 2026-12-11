"""Static: where the client builds exd/exh page paths (strings '%s_%d_%s.exd', '%s.exh', 'exd/%s'), which functions use them, and the
call chain into the resource loader. Read-only on the exe copy. Run with work/original-client-study/venv python -I -B."""
import os, re, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'lane-flight'))
from _lf import *   # noqa
import pefile
pe = pefile.PE(data=data, fast_load=True)
lo, hi = text_range(); t0 = rva2off(lo); seg = data[t0:t0 + TEXT.SizeOfRawData]

def rva_of_str(s):
    i = data.find(s)
    return pe.get_rva_from_offset(i) if i >= 0 else None

def lea_refs(target):
    out = []
    for m in re.finditer(rb'[\x48\x4c]\x8d[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]', seg):
        o = m.start(); d = struct.unpack_from('<i', seg, o + 3)[0]
        if lo + o + 7 + d == target: out.append(lo + o)
    return out

if __name__ == '__main__':
    for s in (b'%s_%d_%s.exd\x00', b'%s_%d.exd\x00', b'%s.exh\x00', b'exd/%s\x00', b'exd/\x00'):
        r = rva_of_str(s)
        refs = lea_refs(r) if r else []
        print(s, hex(r) if r else None, [(hex(x), hex(func_of(x)[0]) if func_of(x) else None) for x in refs])
