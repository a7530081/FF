# Find .text instructions using director-event constants (0x40000001..0x40000010, 0x80000001..0x80000030) as immediates.
# MEASURED-STATIC: which DirectorUpdate sub-events this build's client code tests, and in which functions.
import sys, os, struct, collections; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _w import *
from _lf import _seg
lo, seg = _seg()
want = set(range(0x40000001, 0x40000011)) | set(range(0x80000001, 0x80000031))
hits = collections.defaultdict(set)
for p in range(len(seg) - 4):
    v = struct.unpack_from('<I', seg, p)[0]
    if v in want:
        for back in range(1, 8):
            st = lo + p - back
            ins = dis(st, 16, 1)
            if ins and ins[0].size == back + 4 and ins[0].mnemonic in ('cmp', 'sub', 'mov', 'add', 'lea'):
                f = func_of(st)
                hits[v].add((f[0] if f else 0, ins[0].mnemonic))
                break
out = []
for v in sorted(hits):
    fs = sorted(hits[v])
    out.append(f'0x{v:08x}: ' + ' '.join(f'{a:x}/{m}' for a, m in fs[:12]) + (' ...' if len(fs) > 12 else ''))
open(os.path.join(HERE, 's6_imm_scan.txt'), 'w').write('\n'.join(out) + '\n')
print('\n'.join(out))
