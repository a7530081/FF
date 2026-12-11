# Dump TC Condition sheet (read-only, already-exported named_tables via project reader) to find the server-controlled rows.
import sys
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, 'D:/Download/remake/work/original-client-run/sheets')
from _s import rd
s = rd('Condition')
ks = sorted(s.rows)
print('rows', len(ks), ks[:5], ks[-3:])
print('cols', list(s.rows[ks[0]].keys()))
for k in ks:
    r = s.rows[k]
    print(k, {a: b for a, b in r.items() if b not in (0, False, '', None)})
