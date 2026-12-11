# collect ClientTrigger (0xa6ed60) call sites and the ecx immediate set just before each call
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from calls import *
cmds = {}
for s, k in callers(0xa6ed60):
    ins = dis(s - 0x30, 0x30 + 5)
    ecx = None
    for i in ins:
        if i.address - IB >= s: break
        m = re.match(r'(ecx|rcx), (0x[0-9a-f]+|\d+)$', i.op_str)
        if i.mnemonic == 'mov' and m: ecx = int(m.group(2), 0)
        elif i.mnemonic == 'lea' and i.op_str.startswith('ecx, [r'): ecx = 'lea:' + i.op_str
        elif re.match(r'(ecx|rcx), ', i.op_str) and i.mnemonic in ('mov', 'xor', 'movzx'): ecx = i.mnemonic + ' ' + i.op_str
    cmds.setdefault(str(ecx), []).append(hex(s))
for c in sorted(cmds, key=lambda x: (len(x), x)):
    print(c if not c.isdigit() else hex(int(c)), cmds[c][:4], len(cmds[c]))
