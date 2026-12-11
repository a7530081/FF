# Search TC LogMessage text for a substring (read-only, via project reader). usage: logfind.py TEXT [ids...]
import sys
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, 'D:/Download/remake/work/original-client-run/sheets')
from _s import rd
s = rd('LogMessage')
q = sys.argv[1]
for k, r in s.rows.items():
    for a, v in r.items():
        if isinstance(v, str) and q in v and not a.endswith('RawHex'):
            print(k, a, v[:80])
for x in sys.argv[2:]:
    r = s.rows.get(int(x, 0)) or {}
    print('row', x, [v for a, v in r.items() if isinstance(v, str) and v and not a.endswith('RawHex')][:1])
