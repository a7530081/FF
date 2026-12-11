# Cases of the ACS dispatcher that call into PlayerState (0x2940648) / UIState (0x293fc10) setters: candidate unlock categories.
import sys, re, json
sys.path.insert(0, r'D:\Download\remake\work\lane-flight')
from _lf import *
sys.stdout.reconfigure(encoding='utf-8')
TBL = 0xa811a4; DEFAULT = 0xa81153
cases = {}
for c in range(0, 0x73d):
    t = u32(TBL + 4 * c)
    if t != DEFAULT: cases.setdefault(t, []).append(c)
for t, cs in sorted(cases.items()):
    ins = []
    for i in dis(t, 0x300):
        ins.append(i)
        if (i.mnemonic == 'jmp' and 'a81153' in i.op_str) or i.mnemonic in ('ret', 'int3'): break
    lines = [dline(i) for i in ins]
    txt = '\n'.join(lines)
    if '-> 2940648' in txt or '-> 293fc10' in txt:
        calls = re.findall(r'call ([0-9a-f]+)$', txt, re.M)
        imms = sorted(set(int(x, 16) for x in re.findall(r'(?:ecx|edx), (0x[0-9a-f]+)$', txt, re.M)))
        print('cats', cs, 'case %x' % t, 'len', len(ins), 'calls', calls[:8], 'imm', [hex(x) for x in imms][:8])
