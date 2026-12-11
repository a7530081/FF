# Read-only: for each Quest row, the columns holding a given ENpc id and the ACTOR0 column (Column2). E19 issuer check.
import sys
sys.path.insert(0, 'D:/Download/remake/work/original-client-run/sheets')
from _s import rd
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
q = rd('Quest'); en = rd('ENpcResident')
target = int(sys.argv[1])
for a in sys.argv[2:]:
    r = q.rows.get(int(a))
    cols = [k for k, v in r.items() if v == target]
    c2 = r.get('Column2')
    print(a, r.get('Column0'), 'cols==%d:' % target, cols, 'Column1', r.get('Column1'), 'Column2', c2, [x for x in (en.rows.get(c2) or {}).values() if isinstance(x, str)][:1])
