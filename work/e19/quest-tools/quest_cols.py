# Read-only: print the leading columns of Quest rows (E19 issuer check). Usage: quest_cols.py 66060 70058
import sys
sys.path.insert(0, 'D:/Download/remake/work/original-client-run/sheets')
from _s import rd
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
q = rd('Quest'); en = rd('ENpcResident')
for a in sys.argv[1:]:
    r = q.rows.get(int(a))
    items = list(r.items())[:16]
    print(a, items)
    for k, v in items:
        if isinstance(v, int) and 1000000 <= v < 1100000:
            e = en.rows.get(v)
            print('   ', k, v, [x for x in (e or {}).values() if isinstance(x, str)][:1])
