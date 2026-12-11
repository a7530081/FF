# find ascii/utf16 strings and their rip xrefs (read-only on exe copy)
import sys, os, re
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'original-client-study'))
from e2_pe import *
import e2_xref
idx = e2_xref.load()
for pat in sys.argv[1:]:
    for m in re.finditer(re.escape(pat.encode()), data):
        o = m.start(); r = off2rva(o)
        # string start
        s = o
        while s > 0 and data[s-1] >= 0x20 and data[s-1] < 0x7f: s -= 1
        e = data.index(b'\0', o)
        rs = off2rva(s)
        refs = idx.get(rs, [])
        print(hex(rs), data[s:e][:80], [hex(x) + '@' + (hex(func_of(x)[0]) if func_of(x) else '?') for x in refs][:12])
