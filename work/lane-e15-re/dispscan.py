# Find instructions containing a given 32-bit displacement (e.g. 0x19e2c) in .text. usage: dispscan.py HEXDISP
import sys, os, struct, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from _lp import *
v = int(sys.argv[1], 16); pat = struct.pack('<I', v)
lo, hi = text_range(); t0 = rva2off(lo); seg = data[t0:t0 + TEXT.SizeOfRawData]
i = seg.find(pat); seen = set()
while i != -1:
    p = lo + i
    for back in range(2, 10):
        ins = dis(p - back, 16, 1)
        if ins and ins[0].size >= back + 4 and hex(v) in ins[0].op_str and (p - back) not in seen:
            seen.add(p - back); f = func_of(p - back)
            print(f'{p-back:08x} f={(f[0] if f else 0):x} {ins[0].mnemonic} {ins[0].op_str}'); break
    i = seg.find(pat, i + 1)
