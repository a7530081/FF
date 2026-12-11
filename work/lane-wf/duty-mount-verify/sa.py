import sys
from pathlib import Path
sys.path.insert(0, 'D:/Download/remake/tools/job_audit')
from local_excel import read_sheet
ROOT = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
sys.stdout.reconfigure(encoding='utf-8')
def S(n, rows=None): return read_sheet(ROOT, n, None, row_ids=set(rows) if rows else None)
def at(s, r, off): return [(c['name'], hex(c['type']), r.get(c['name'])) for c in s.columns if c['offset'] == off]
lm = S('LogMessage', [1531, 7100]); 
for i in (1531, 7100):
    print(i, {k: v for k, v in lm.rows[i].items()})
ict = S('InstanceContentType'); c0 = ict.columns[0]['name']
print('ICT cols', [(c['name'], hex(c['type']), c['offset']) for c in ict.columns])
print({r: [v for v in row.values()] for r, row in ict.rows.items()})
ic = S('InstanceContent', [1, 2]); r = ic.rows[1]
for off in (0x84, 0x88, 0x9e, 0xa7, 0x80, 0x8a): print('IC1 +%x' % off, at(ic, r, off))
cfc = S('ContentFinderCondition', [4]); r = cfc.rows[4]
print('CFC4 strings', [(c['offset'], r[c['name']]) for c in cfc.columns if isinstance(r[c['name']], str)])
print('CFC4 +0x76', at(cfc, r, 0x76))
si = S('ScreenImage', [3, 4, 5, 102]); print({k: list(v.values()) for k, v in si.rows.items()}, [(c['name'], c['offset'], hex(c['type'])) for c in si.columns])
bg = S('BGM', [18, 121, 262]); print({k: [v for v in row.values() if isinstance(v, str)] for k, row in bg.rows.items()})
