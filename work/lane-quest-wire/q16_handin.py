# Hand-over item path: where pending inventory operations of kind 0x180 are created and who touches HandIn container 2005 (0x7d5).
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _q import *
from _lf import _seg
import struct
lo, seg = _seg()
out = []
for val in (0x180, 0x7d5):
    imm = struct.pack('<I', val)
    p = 0
    while True:
        p = seg.find(imm, p + 1)
        if p < 0: break
        for back in range(1, 9):
            ins = list(dis(lo + p - back, 16))
            if ins and ins[0].address - IB == lo + p - back and hex(val) in ins[0].op_str and ins[0].size >= back + 4:
                f = func_of(lo + p - back)
                out.append(f'{val:#x} {lo+p-back:x} fn {f[0] if f else 0:x}: {ins[0].mnemonic} {ins[0].op_str}')
                break
save('q16_handin.txt', '\n'.join(out) + '\n'); print('\n'.join(l for l in out if 'cmp' not in l or '0x7d5' in l)[:5000])
