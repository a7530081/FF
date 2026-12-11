# imm.py <hex imm> <lo> <hi>: instructions with a 32-bit immediate == imm inside [lo,hi)
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _x import *
from _lf import _seg
import re
lo, seg = _seg()
v = int(sys.argv[1], 16); a = int(sys.argv[2], 16); b = int(sys.argv[3], 16)
pat = struct.pack('<I', v)
for m in re.finditer(re.escape(pat), seg[a - lo:b - lo]):
    p = a + m.start()
    for back in range(1, 8):
        ins = dis(p - back, 16, 1)
        if ins and ins[0].size == back + 4 and ins[0].op_str.endswith(hex(v) if v > 9 else str(v)):
            f = func_of(p)
            print('%x func %x  %s %s' % (p - back, f[0] if f else 0, ins[0].mnemonic, ins[0].op_str)); break
