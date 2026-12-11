# ClientTrigger (client opcode 119, 32 B) send sites: callers of builders 0xa6ed60 / 0xa6ee20; resolve the command id (ecx) and p1..p3 when immediate.
# MEASURED-STATIC: command ids present in this build, with caller function RVAs.
import sys, os, re, collections; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _w import *
res = callers_many([0xa6ed60, 0xa6ee20])
rows = collections.defaultdict(list)
for tgt, sites in res.items():
    for site, kind in sites:
        back = dis(site - 0x60, 0x60 + 5)
        # keep only instructions that end exactly at site (alignment heuristic): re-disassemble from several starts
        best = None
        for st in range(site - 0x60, site - 0x10):
            ins = dis(st, site - st + 5)
            if ins and ins[-1].address - IB == site:
                best = ins; break
        regs = {}
        if best:
            for i in best[:-1]:
                m = re.match(r'(e?c?x|ecx|edx|r8d|r9d), (0x[0-9a-f]+|\d+)$', i.op_str)
                if i.mnemonic == 'mov' and m:
                    regs[m.group(1)] = int(m.group(2), 0)
                elif i.mnemonic == 'xor':
                    m2 = re.match(r'(\w+), (\w+)$', i.op_str)
                    if m2 and m2.group(1) == m2.group(2):
                        regs[m2.group(1)] = 0
                else:
                    # register overwritten by something else
                    for r in ('ecx', 'edx', 'r8d', 'r9d'):
                        if i.op_str.startswith(r + ',') and i.mnemonic in ('mov', 'lea', 'movzx', 'movsx', 'add', 'sub', 'or', 'and'):
                            regs.pop(r, None)
        f = func_of(site)
        cmd = regs.get('ecx')
        rows[cmd].append(f'{site:x} fn={f[0] if f else 0:x} {kind} {"ee20" if tgt==0xa6ee20 else "ed60"} p1={regs.get("edx")} p2={regs.get("r8d")} p3={regs.get("r9d")}')
out = []
for cmd in sorted(rows, key=lambda c: (c is None, c or 0)):
    out.append(f'CT {cmd} (0x{cmd:x}):' if cmd is not None else 'CT <non-immediate>:')
    out += ['    ' + r for r in rows[cmd]]
open(os.path.join(HERE, 's5_ct_scan.txt'), 'w').write('\n'.join(out) + '\n')
print(len(out)); print(' '.join(str(c) for c in sorted(k for k in rows if k is not None)))
