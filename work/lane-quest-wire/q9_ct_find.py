# Locate ClientTrigger (op 119) send sites for given command ids even when the id is not a plain "mov ecx, imm"
# (e.g. lea ecx,[rXX+imm], or set far before the call): any instruction in the 0x80 bytes before a call to the CT
# builders 0xa6ed60 / 0xa6ee20 whose text contains the immediate. MEASURED-STATIC (candidate sites; verify by dump).
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _q import *
IDS = [int(x, 0) for x in sys.argv[1:]] or [105, 108]
res = callers_many([0xa6ed60, 0xa6ee20])
out = []
for tgt, sites in res.items():
    for site, kind in sites:
        best = None
        for st in range(site - 0x80, site - 0x8):
            x = dis(st, site - st + 5)
            if x and x[-1].address - IB == site:
                best = x; break
        if not best: continue
        for i in best[:-1]:
            for v in IDS:
                if re.search(r'(?<![0-9a-fx])(%s|%d)\b' % (hex(v), v), i.op_str) and ('ecx' in i.op_str or 'rcx' in i.op_str or i.mnemonic in ('cmp',)):
                    f = func_of(site)
                    out.append(f'CT {v}? site {site:x} fn={f[0] if f else 0:x} via {i.address-IB:x}: {i.mnemonic} {i.op_str}')
save('q9_ct_find.txt', '\n'.join(sorted(set(out))) + '\n'); print('\n'.join(sorted(set(out))))
