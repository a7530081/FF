# cond_calls.py <func> <imm>: call sites of <func> (E8 rel32) whose preceding 6 instructions load edx with <imm>; prints the r8b setup too
import sys, struct
from _pe import *
t = int(sys.argv[1], 16); imm = int(sys.argv[2], 16)
lo, hi = text_range(); o0 = rva2off(lo); blob = data[o0:o0 + (hi - lo)]
i = blob.find(b'\xe8')
while i >= 0:
    if i + 5 <= len(blob) and lo + i + 5 + struct.unpack_from('<i', blob, i + 1)[0] == t:
        site = lo + i
        pre = []
        for back in range(100, 0, -1):
            ins = dis(site - back, back + 5)
            if ins and ins[-1].address - IB == site:
                pre = ins[-16:-1]
                break
        txt = '; '.join('%s %s' % (p.mnemonic, p.op_str) for p in pre)
        import re
        if re.search(r'mov edx, 0x%x(;|$)' % imm, txt):
            f = func_of(site)
            print('%08x func %s :: %s' % (site, tuple(hex(x) for x in (f or ())), txt))
    i = blob.find(b'\xe8', i + 1)


