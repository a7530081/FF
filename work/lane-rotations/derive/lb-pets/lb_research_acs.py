"""Read-only static look at TC exe ActorControl handlers 504/505/506 (LB candidates, Kawari names SetLimitBreak/UnkLimitBreakController).
Run with work/original-client-study/venv python. Prints disassembly; writes _lb_acs.txt under LB/."""
import sys, os
sys.path.insert(0, 'D:/Download/remake/work/original-client-study')
os.chdir('D:/Download/remake/work/original-client-study')
from e2_pe import *
out = []
for cat, rva in ((504, 0xa7a7f8), (505, 0xa7a848), (506, 0xa7a7e7)):
    out.append(f'==== category {cat} handler {rva:#x}')
    ins = dis(rva, 160, 40)
    out.append(fmt(ins))
    for i in ins:
        if i.mnemonic == 'call':
            try:
                t = int(i.op_str, 16) - IB
            except ValueError:
                continue
            out.append(f'---- callee {t:#x}')
            out.append(fmt(dis(t, 220, 60)))
txt = '\n'.join(out)
open('D:/Download/remake/work/lane-rotations/derive/lb-pets/_lb_acs.txt', 'w').write(txt)
print(txt)
