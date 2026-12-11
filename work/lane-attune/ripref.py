# ripref.py <target_rva> [span]: instructions in .text whose rip-relative operand lands in [target, target+span) (read-only scan)
import sys
from _pe import *
t = int(sys.argv[1], 16); span = int(sys.argv[2], 16) if len(sys.argv) > 2 else 1
lo, hi = text_range()
o0 = rva2off(lo); blob = data[o0:o0 + (hi - lo)]
import struct
out = []
# brute force: every 4-byte window as disp32 where insn end = window+4+k (k in 0..4 for imm bytes); verify with capstone
for i in range(0, len(blob) - 4):
    d = struct.unpack_from('<i', blob, i)[0]
    for k in (0, 1, 4):
        tgt = lo + i + 4 + k + d
        if t <= tgt < t + span:
            for back in range(7, 1, -1):
                s = i - back
                if s < 0:
                    continue
                ins = list(md.disasm(blob[s:s + 16], IB + lo + s, 1))
                if ins and ins[0].size == back + 4 + k and 'rip' in ins[0].op_str:
                    out.append((lo + s, '%s %s' % (ins[0].mnemonic, ins[0].op_str), func_of(lo + s)))
                    break
seen = set()
for r, txt, f in out:
    if r in seen:
        continue
    seen.add(r)
    print('%08x %-60s func %s' % (r, txt, tuple(hex(x) for x in (f or ()))))

