# imm.py <hex imm32> : instructions in .text with that imm32 (read-only)
import sys, os, struct
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'lane-attune'))
from _pe import *
lo, hi = text_range(); o0 = rva2off(lo); blob = data[o0:o0 + (hi - lo)]
v = int(sys.argv[1], 16); pat = struct.pack('<I', v); i = blob.find(pat); n = 0
while i >= 0 and n < int(sys.argv[2]) if len(sys.argv) > 2 else i >= 0:
    for back in range(1, 8):
        ins = list(md.disasm(blob[i - back:i + 12], IB + lo + i - back, 1))
        if ins and ins[0].size == back + 4 and ('0x%x' % v) in ins[0].op_str:
            f = func_of(lo + i - back)
            print('%08x %s %s  func %s' % (lo + i - back, ins[0].mnemonic, ins[0].op_str, hex(f[0]) if f else None)); n += 1
            break
    i = blob.find(pat, i + 1)
