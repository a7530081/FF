# within [lo,hi), list IPC builds: 'mov dword ptr [rsp+X], imm' (opcode) + 'mov qword ptr [rsp+X+8], size' near a call to a sender
import sys, os, re
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'original-client-study'))
from e2_pe import *
lo, hi = int(sys.argv[1], 16), int(sys.argv[2], 16)
ins = dis(lo, hi - lo)
for k, i in enumerate(ins):
    if i.mnemonic == 'call' and i.op_str in ('0x14045c3e0', '0x14045c420', '0x14045c460'):
        win = ins[max(0, k - 25):k]
        op = [w for w in win if w.mnemonic == 'mov' and re.match(r'dword ptr \[rsp \+ 0x20\], 0x', w.op_str)]
        sz = [w for w in win if w.mnemonic == 'mov' and re.match(r'qword ptr \[rsp \+ 0x28\], 0x', w.op_str)]
        f = func_of(i.address - IB)
        print(hex(i.address - IB), 'fn', f and hex(f[0]), i.op_str, 'op', op and op[-1].op_str.split(', ')[1], 'size', sz and sz[-1].op_str.split(', ')[1])
