# automove: find instructions in a .text range whose memory operand has displacement DISP and that write it
# (mov/or/and with a mem destination). usage: scan_writes.py lo hi disp_hex [disp_hex...]
import sys
sys.path.insert(0, r'D:\Download\remake\work\original-client-study')
from e2_pe import *
from capstone import x86
lo, hi = int(sys.argv[1], 16), int(sys.argv[2], 16)
disps = {int(x, 16) for x in sys.argv[3:]}
fs = [f for f in functions() if lo <= f[0] < hi]
for b, e in fs:
    for i in md.disasm(rd(b, e - b), IB + b):
        if not i.operands or i.mnemonic.startswith(('cmp', 'test', 'j', 'call', 'lea')): continue
        o = i.operands[0]
        if o.type == x86.X86_OP_MEM and o.mem.disp in disps and o.mem.base != x86.X86_REG_RIP and o.mem.base not in (x86.X86_REG_RSP, x86.X86_REG_RBP):
            print(f'{i.address-IB:08x} (f {b:x}): {i.mnemonic} {i.op_str}')
