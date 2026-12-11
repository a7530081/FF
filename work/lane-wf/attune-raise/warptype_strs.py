# warptype_strs.py: WARP_TYPE_* Lua-constant strings in the exe and the code that references each (read-only).
import re, struct
from d import *
hits = [(m.start(), m.group(0)) for m in re.finditer(rb'WARP_TYPE_[A-Z_0-9]+\x00', data)]
tlo, thi = text_range(); o0 = rva2off(tlo); blob = data[o0:o0+(thi-tlo)]
for off, s in hits:
    rva = off2rva(off); refs = []
    for m in re.finditer(rb'\x48\x8d[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]|\x4c\x8d[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]', blob):
        i = m.start(); d_ = struct.unpack_from('<i', blob, i+3)[0]
        if tlo + i + 7 + d_ == rva: refs.append(tlo+i)
    print(hex(rva), s[:-1].decode(), [hex(r) for r in refs])
    for r in refs[:1]:
        for i in dis(r-0x18, 0x40): print('    %08x: %s %s' % (i.address-IB, i.mnemonic, i.op_str))
