# Find instructions in .text with a rip-relative operand whose target lies in [LO, HI). usage: ripscan.py LO HI [LO2 HI2 ...]
# Pure python: for each 4-byte alignment, unpack all int32 and test pos+4+disp (+0..5 for trailing imm) against ranges.
import sys, os, re, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from _lp import *
R = [(int(sys.argv[i], 16), int(sys.argv[i+1], 16)) for i in range(1, len(sys.argv), 2)]
lo, hi = text_range(); t0 = rva2off(lo); seg = data[t0:t0 + TEXT.SizeOfRawData]
cands = []
for al in range(4):
    m = (len(seg) - al) // 4 * 4
    vals = struct.unpack_from(f'<{m//4}i', seg, al)
    for LO, HI in R:
        for k, v in enumerate(vals):
            t = lo + al + 4*k + 4 + v
            if LO - 5 <= t < HI: cands.append(lo + al + 4*k)
seen = set()
for p in sorted(cands):
    for back in range(2, 9):
        st = p - back
        ins = dis(st, 16, 1)
        if not ins: continue
        ins = ins[0]
        if ins.size < back + 4: continue
        m = re.search(r'\[rip ([+-]) (0x[0-9a-f]+)\]', ins.op_str)
        if not m: continue
        t = st + ins.size + (int(m.group(2), 16) * (1 if m.group(1) == '+' else -1))
        if any(LO <= t < HI for LO, HI in R) and st not in seen:
            seen.add(st); f = func_of(st)
            print(f'{st:08x} f={(f[0] if f else 0):x} tgt={t:x} {ins.mnemonic} {ins.op_str}')
            break
