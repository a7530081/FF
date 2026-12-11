# Callers of the "UI returns a result to the scene" wrappers b41dd0(handler, params, count, block32) and
# EventSceneModule 16b3e80(module, params, count, block32): report the last r9 write before each call, to find who
# passes a 32-byte block (only non-null block -> EventReturn 512, a6c6f0). MEASURED-STATIC.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _q import *
res = callers_many([0xb41dd0, 0x16b3e80])
out = []
for tgt, sites in res.items():
    for site, kind in sites:
        best = None
        for st in range(site - 0x60, site - 0x4):
            x = dis(st, site - st + 5)
            if x and x[-1].address - IB == site:
                best = x; break
        last = None
        if best:
            for i in best[:-1]:
                if re.match(r'r9[dwb]?\b', i.op_str) and i.mnemonic in ('mov', 'lea', 'xor', 'movzx', 'cmovne', 'cmove', 'add', 'sub', 'or', 'and'):
                    last = f'{i.address-IB:x}: {i.mnemonic} {i.op_str}'
        f = func_of(site)
        nz = not (last and (last.split(': ')[1].startswith('xor r9d, r9d')))
        out.append(f"{'BLOCK? ' if nz else '       '}{tgt:x} <- {site:x} {kind} fn={f[0] if f else 0:x} r9: {last}")
out.sort()
save('q6_resume_block.txt', '\n'.join(out) + '\n'); print('\n'.join(o for o in out if o.startswith('BLOCK')))
