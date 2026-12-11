# disp.py <hexdisp> : instructions in .text with memory operand displacement == disp (32-bit disp encodings)
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _x import *
from _lf import _seg
import re
lo, seg = _seg()
for a in sys.argv[1:]:
    d = int(a, 16); pat = struct.pack('<I', d); out = []
    for m in re.finditer(re.escape(pat), seg):
        p = lo + m.start()
        for back in range(2, 6):
            ins = dis(p - back, 16, 1)
            if ins and ('+ %#x]' % d) in ins[0].op_str and ins[0].size >= back + 4:
                f = func_of(p)
                out.append('%x func %x  %s %s' % (p - back, f[0] if f else 0, ins[0].mnemonic, ins[0].op_str)); break
    sv('disp_%x.txt' % d, '\n'.join(out)); print('== disp %#x: %d' % (d, len(out))); print('\n'.join(out))
