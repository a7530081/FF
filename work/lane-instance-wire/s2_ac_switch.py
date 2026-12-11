# Decode the ActorControl/Self/Target category switch (0xa73d80 -> table 0xa811a4, categories 0..0x73c; >0x76c and 0x76c separate).
# MEASURED-STATIC: prints, for the categories this lane needs, the case address and the direct calls / rip globals in the case.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _w import *
import collections
TBL = 0xa811a4
tgt = [IB*0 + u32(TBL + 4*c) for c in range(0x73d)]
cnt = collections.Counter(tgt)
DEFAULT = cnt.most_common(1)[0][0]
WANT = [2,3,4,6,7,8,9,10,11,12,13,14,15,20,21,24,34,38,39,41,43,80,81,84,87,89,99,100,101,102,103,106,109,123,130,131,132,135,138,142,161,164,165,170,199,200,201,203,204,207,210,212,253,265,266,267,516,517,519,521,915,931,932]
out = [f'table 0x{TBL:x}, default case 0x{DEFAULT:x} ({cnt[DEFAULT]} categories)', 'non-default categories: ' + ' '.join(str(c) for c in range(0x73d) if tgt[c] != DEFAULT)]
for c in WANT:
    t = tgt[c]
    if t == DEFAULT:
        out.append(f'cat {c} (0x{c:x}): DEFAULT'); continue
    lines = []
    for i in dis(t, 0x140):
        s = dline(i)
        if i.mnemonic == 'call' or 'rip' in i.op_str or i.mnemonic.startswith('j') and i.mnemonic != 'jmp':
            lines.append('    ' + s)
        if i.mnemonic == 'jmp':
            lines.append('    ' + s); break
    out.append(f'cat {c} (0x{c:x}): case 0x{t:x}\n' + '\n'.join(lines[:14]))
open(os.path.join(HERE, 's2_ac_switch.txt'), 'w').write('\n'.join(out) + '\n')
print('\n'.join(out[:2]))
