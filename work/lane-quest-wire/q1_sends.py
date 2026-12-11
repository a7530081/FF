# Locate client sends by header store: dword opcode at [r+X] and qword size at [r+X+8] (same method as e2_client.py),
# but for opcodes the e2 table missed (247 = 632 B upload, 512 = EventReturn+items), by scanning for the size immediate.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _q import *
out = []
for size in (0x278, 0x48):
    for a in find_imm_stores(size, 'qword'):
        f = func_of(a)
        # look back 0x80 for a dword opcode store
        ins = dis(a - 0x60, 0x60 + 12)
        ops = [i for i in ins if i.address - IB < a and i.mnemonic == 'mov' and i.op_str.startswith('dword') and re.search(r', (0x[0-9a-f]+|\d+)$', i.op_str)]
        cand = [(i.address - IB, int(re.search(r', (0x[0-9a-f]+|\d+)$', i.op_str).group(1), 0)) for i in ops]
        cand = [c for c in cand if 0x65 <= c[1] <= 0x3ff]
        out.append(f'size {size:#x} store {a:x} fn={f[0] if f else 0:x} opcode-cands={[(hex(x), v) for x, v in cand]}')
save('q1_sends.txt', '\n'.join(out) + '\n'); print('\n'.join(o for o in out if 'opcode-cands=[]' not in o))
