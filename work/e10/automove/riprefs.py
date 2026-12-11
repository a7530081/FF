# automove: find RIP-relative operands (any instruction) whose target is in [lo,hi). Brute force: decode every
# candidate disp32 position whose target lands in range, then confirm with capstone. usage: riprefs.py lo hi
import sys, struct
sys.path.insert(0, r'D:\Download\remake\work\original-client-study')
from e2_pe import *
lo_t, hi_t = int(sys.argv[1], 16), int(sys.argv[2], 16)
tlo, thi = text_range(); t0 = rva2off(tlo); seg = data[t0:t0 + TEXT.SizeOfRawData]
seen = set()
for o in range(len(seg) - 4):
    d = struct.unpack_from('<i', seg, o)[0]
    # instruction end is o+4 (+ imm bytes); allow imm of 0,1,2,4
    for imm in (0, 1, 2, 4):
        t = tlo + o + 4 + imm + d
        if lo_t <= t < hi_t:
            for back in range(2, 5):
                st = tlo + o - back
                ins = dis(st, 16, 1)
                if not ins: continue
                i = ins[0]
                if i.size == back + 4 + imm and 'rip' in i.op_str and st not in seen:
                    seen.add(st)
                    f = func_of(st)
                    print(f'{st:08x}: {i.mnemonic} {i.op_str}  -> {t:x}  func {f[0]:x}' if f else f'{st:08x}: {i.mnemonic} {i.op_str} -> {t:x}')
