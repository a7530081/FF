# InstanceContentDirector::ProcessDirectorSpecificDirectorUpdate 0x1895300: category 0x40000001 + index (0..0x13) jump table.
# MEASURED-STATIC: which sub-events exist and the calls each makes. Also the common ContentDirector table 0xb5b890 (0x80000001..0x8000002b).
import sys, os, re; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _w import *
def table_after(fn, n, bias, label):
    ins = dis(fn, 0x60)
    tbl = None
    for i in dis(fn, 0x80):
        m = re.search(r'\[r\w+ \+ r\w+\*4 \+ (0x[0-9a-f]+)\]', i.op_str)
        if m: tbl = int(m.group(1), 16); break
    out = [f'{label}: table 0x{tbl:x}']
    seen = {}
    for k in range(n + 1):
        t = u32(tbl + 4*k)
        calls = []
        for i in dis(t, 0x120):
            if i.mnemonic == 'call':
                calls.append(dline(i).split(';')[-1].strip())
            if i.mnemonic in ('jmp', 'ret'):
                break
        out.append(f'  0x{bias + k:08x}: case 0x{t:x} ' + ('(same as 0x%08x)' % seen[t] if t in seen else ' '.join(calls[:6])))
        seen.setdefault(t, bias + k)
    return out
out = table_after(0x1895300, 0x13, 0x40000001, 'InstanceContentDirector specific (0x1895300)')
out += table_after(0xb5b890, 0x2a, 0x80000001, 'ContentDirector common (0xb5b890)')
open(os.path.join(HERE, 's9_icd_switch.txt'), 'w').write('\n'.join(out) + '\n')
print('\n'.join(out))
