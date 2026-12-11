import sys, json
from pathlib import Path
sys.path.insert(0, 'D:/Download/remake/tools/job_audit')
from local_excel import read_sheet
ROOT = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
sys.stdout.reconfigure(encoding='utf-8')
cfc = read_sheet(ROOT, 'ContentFinderCondition', None); ic = read_sheet(ROOT, 'InstanceContent', None)
def at(s, r, off): return [(c['name'], hex(c['type']), r.get(c['name'])) for c in s.columns if c['offset'] == off]
for i in (1, 2, 3, 4):
    r = cfc.rows[i]; print('CFC', i, r['Column0'], [(c['name'], c['offset'], r[c['name']]) for c in cfc.columns if c['offset'] in (0x38,0x3a,0x3c,0x3e,0x40,0x42,0x44,0x46,0x48,0x4a,0x70,0x71,0x72)])
for i in (1, 2, 3, 4):
    r = ic.rows[i]; print('IC', i, 'type', at(ic, r, 0x9e), '+8a', at(ic, r, 0x8a), '+84', at(ic, r, 0x84), '+88', at(ic, r, 0x88))
print(json.dumps({k: v for k, v in json.load(open('D:/Download/remake/data/original-client/duties/cfc-4.json', encoding='utf-8')).items() if not isinstance(v, (list, dict))}, ensure_ascii=False)[:900])
