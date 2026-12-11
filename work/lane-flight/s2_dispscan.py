# Step 2: find every .text instruction whose memory operand uses displacement DISP (hex) with a non-rip base.
# usage: s2_dispscan.py 5e9 [more disps]   -> lines "rva fn insn"
import sys, os, re, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _lf import *
from _lf import _seg
sys.stdout.reconfigure(encoding='utf-8')
lo, seg = _seg()
for a in sys.argv[1:]:
    disp = int(a, 16)
    pat = struct.pack('<i', disp)
    print(f'== disp {disp:#x}')
    p = seg.find(pat)
    seen = set()
    while p != -1:
        for back in range(2, 8):
            st = lo + p - back
            ins = dis(st, 16, 1)
            if not ins:
                continue
            i = ins[0]
            if i.size < back + 4 or 'rip' in i.op_str:
                continue
            if re.search(r'\[[a-z0-9]+( \+ [a-z0-9]+(\*\d)?)? \+ ' + hex(disp) + r'\]', i.op_str) and st not in seen:
                seen.add(st)
                f = func_of(st)
                print(f'  {st:08x} fn={(f[0] if f else 0):x} {i.mnemonic} {i.op_str}')
                break
        p = seg.find(pat, p + 1)
