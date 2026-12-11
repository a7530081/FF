"""E25-C companion of tools/job_audit/check_enemy_names.py (which reads only tools/engine_route/evidence/enemies/enemy-bindings.json):
checks that every BNpcName text in kill-bindings.json, spawn-groups-e25c.json and the playable.json kills equals the installed TC
BNpcName sheet column 0 verbatim.  Exit 1 on any mismatch."""
import json, sys
from pathlib import Path
ROOT = 'D:/Download/remake/'
sys.path.insert(0, ROOT + 'tools/job_audit')
from local_excel import read_sheet  # noqa: E402
names = read_sheet(Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd'), 'BNpcName', source_columns={0})
Q = ROOT + 'data/original-client/quests/'
items = [('kill-bindings', b['bnpcNameId'], b['name']) for b in json.load(open(Q + 'kill-bindings.json', encoding='utf-8'))['bindings']]
items += [('spawn-groups', g['bnpcNameId'], g['tcName']) for g in json.load(open(Q + 'spawn-groups-e25c.json', encoding='utf-8'))['groups']]
items += [('playable %d' % q['questId'], k['bnpcNameId'], k['name']) for q in json.load(open(Q + 'playable.json', encoding='utf-8'))['quests'] for s in q['steps'] for k in s.get('kills', [])]
bad = [(w, i, n, (names.rows.get(i) or {}).get('Column0')) for w, i, n in items if (names.rows.get(i) or {}).get('Column0') != n]
print('%d names checked, %d issues' % (len(items), len(bad)))
for b in bad[:30]:
    print('  ', b)
sys.exit(1 if bad else 0)
