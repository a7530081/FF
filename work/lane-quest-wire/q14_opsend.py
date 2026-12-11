# Find client send sites by "mov dword ptr [rsp+disp], <opcode>" followed within 0x30 bytes by a
# "mov qword ptr [rsp+disp+8], <size>" (send header: opcode dword, size qword). Args: opcodes (decimal).
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _q import *
from _lf import _seg
import struct
lo, seg = _seg()
ops = [int(a) for a in sys.argv[1:]]
out = []
for op in ops:
    imm = struct.pack('<I', op)
    for pre in (b'\xc7\x44\x24', b'\xc7\x84\x24', b'\xc7\x45', b'\xc7\x85'):
        p = 0
        while True:
            p = seg.find(pre, p + 1)
            if p < 0: break
            dl = 1 if pre in (b'\xc7\x44\x24', b'\xc7\x45') else 4
            q = p + len(pre) + dl
            if seg[q:q+4] != imm: continue
            site = lo + p
            ins = list(dis(site, 0x50))
            size = None
            for i in ins[1:12]:
                if i.mnemonic == 'mov' and i.op_str.startswith('qword ptr') and ', 0x' in i.op_str:
                    size = int(i.op_str.split(', ')[-1], 16); break
            f = func_of(site)
            out.append(f'op {op}: site {site:x} fn {f[0] if f else 0:x} first={ins[0].op_str if ins else ""} size_store={size}')
save('q14_opsend.txt', '\n'.join(out) + '\n')
print('\n'.join(out))
