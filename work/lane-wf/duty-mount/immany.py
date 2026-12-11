# immany.py <hex imm32>: every instruction in .text whose encoding contains the imm32 (linear disasm of the containing .pdata function)
import sys, os, struct
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'lane-attune'))
from _pe import *
lo, hi = text_range(); o0 = rva2off(lo); blob = data[o0:o0 + (hi - lo)]
for a in sys.argv[1:]:
    v = int(a, 16); pat = struct.pack('<I', v); i = blob.find(pat)
    print('==== %#x' % v)
    while i >= 0:
        r = lo + i; f = func_of(r); done = False
        if f:
            for ins in dis(f[0], f[1] - f[0]):
                s = ins.address - IB
                if s <= r < s + ins.size:
                    print('  %08x func %#x: %s %s' % (s, f[0], ins.mnemonic, ins.op_str)); done = True; break
        if not done:
            for back in range(1, 8):
                ins = dis(r - back, 16, 1)
                if ins and ins[0].size == back + 4:
                    print('  %08x (no pdata): %s %s' % (r - back, ins[0].mnemonic, ins[0].op_str)); break
        i = blob.find(pat, i + 1)
