# imm.py <hex imm32> ... : find mov r32, imm32 (B8+r / 41 B8+r) and lea-less direct uses in .text; prints rva + containing function + the insn
import sys, os, struct
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'lane-attune'))
from _pe import *
lo, hi = text_range(); o0 = rva2off(lo); blob = data[o0:o0 + (hi - lo)]
for a in sys.argv[1:]:
    v = int(a, 16); pat = struct.pack('<I', v); i = blob.find(pat); hits = []
    while i >= 0:
        if i >= 1 and 0xb8 <= blob[i-1] <= 0xbf:
            st = i - 1 - (1 if i >= 2 and blob[i-2] in (0x41,) else 0)
            hits.append(lo + st)
        i = blob.find(pat, i + 1)
    print('==== imm %#x: %d mov hits' % (v, len(hits)))
    for h in hits:
        f = func_of(h); ins = dis(h, 16, 1)
        print('  %08x func %s : %s %s' % (h, hex(f[0]) if f else None, ins[0].mnemonic if ins else '?', ins[0].op_str if ins else ''))
