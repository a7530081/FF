# every 'mov dword ptr [reg+0x94], imm32' with small imm in .text (candidate scene abort-reason stores)
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _x import *
from _lf import _seg
import re
lo, seg = _seg()
out = {}
for m in re.finditer(rb'\xc7[\x80-\x87]\x94\x00\x00\x00(.)\x00\x00\x00', seg, re.S):
    p = lo + m.start(); imm = m.group(1)[0]
    for back in (0, 1):
        ins = dis(p - back, 16, 1)
        if ins and ins[0].mnemonic == 'mov' and '+ 0x94]' in ins[0].op_str and ins[0].size == 10 + back:
            f = func_of(p)
            out.setdefault(imm, []).append((p - back, f[0] if f else 0, ins[0].op_str))
            break
lines = []
for imm in sorted(out):
    lines.append('imm %#x: %d sites' % (imm, len(out[imm])))
    for p, f, o in out[imm]:
        lines.append('    %x func %x  %s' % (p, f, o))
sv('st94.txt', '\n'.join(lines)); print('\n'.join(lines))
