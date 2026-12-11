# find 'mov e?x, IMM' (b8+r imm32 or 41 b8+r) followed within 12 bytes by a call; print site + call target
import sys, os, struct, re
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'original-client-study'))
from e2_pe import *
lo, hi = text_range(); t0 = rva2off(lo); seg = data[t0:t0 + TEXT.SizeOfRawData]
imm = int(sys.argv[1], 16)
pat = struct.pack('<I', imm)
for m in re.finditer(re.escape(pat), seg):
    o = m.start()
    for back in (1, 2):
        b = seg[o-back:o]
        if (back == 1 and 0xb8 <= b[0] <= 0xbf) or (back == 2 and b[0] == 0x41 and 0xb8 <= b[1] <= 0xbf):
            st = lo + o - back
            ins = dis(st, 40, 4)
            f = func_of(st)
            print(hex(st), f and hex(f[0]), ' | '.join(f'{i.mnemonic} {i.op_str}' for i in ins))
