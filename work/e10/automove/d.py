# automove: disassemble the exe copy (read-only). usage: d.py <rva hex> [nbytes dec | f]
import sys
sys.path.insert(0, r'D:\Download\remake\work\original-client-study')
from e2_pe import *
a = int(sys.argv[1], 16)
if len(sys.argv) > 2 and sys.argv[2] == 'f':
    f = func_of(a); print('func', hex(f[0]), hex(f[1])); a, n = f[0], f[1] - f[0]
else:
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 400
def ann(i):
    s = f'{i.address-IB:08x}: {i.bytes.hex():<24} {i.mnemonic} {i.op_str}'
    if i.mnemonic in ('call', 'jmp') and i.op_str.startswith('0x'):
        s += f'   ; ->{int(i.op_str,16)-IB:x}'
    if 'rip +' in i.op_str or 'rip -' in i.op_str:
        for o in i.operands:
            if o.type == capstone.x86.X86_OP_MEM and o.mem.base == capstone.x86.X86_REG_RIP:
                s += f'   ; [{i.address-IB+i.size+o.mem.disp:x}]'
    return s
print('\n'.join(ann(i) for i in dis(a, n)))
