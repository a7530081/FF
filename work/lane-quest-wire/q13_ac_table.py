# Map ActorControl categories (jump table 0xa811a4, 0x73c+1 entries) to handler targets and
# resolve which categories reach given code sites (nearest target <= site).
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _q import *
import struct
N = 0x73d
tab = [struct.unpack_from('<I', data, rva2off(0xa811a4 + 4*i))[0] for i in range(N)]
default = max(set(tab), key=tab.count)
cats = {}
for i, t in enumerate(tab):
    if t != default:
        cats.setdefault(t, []).append(i)
targets = sorted(cats)
def cat_for(site):
    best = None
    for t in targets:
        if t <= site: best = t
    return best, cats.get(best)
lines = [f'default target {default:x} ({tab.count(default)} ids)']
for t in targets:
    lines.append(f'{t:x}: {cats[t]}')
save('q13_ac_table.txt', '\n'.join(lines) + '\n')
sites = [int(a, 16) for a in sys.argv[1:]]
for s in sites:
    t, c = cat_for(s)
    print(hex(s), '-> case target', hex(t), 'AC ids', c)
