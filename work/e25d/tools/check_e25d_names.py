"""E25-D companion of work/e25c/tools/check_e25c_names.py: every BNpcName text in kill-bindings-e25d.json, spawn-groups-e25d.json, the
kills of definitions-e25d.json and the eventEnemyGroups of data-ready-e25d.json must equal the installed TC BNpcName column 0 verbatim.
Also: every E25-D binding names exactly one BNpcName per (quest, seq, BNpcBase).  Exit 1 on any issue."""
import json, sys, collections
from pathlib import Path
ROOT = 'D:/Download/remake/'
sys.path.insert(0, ROOT + 'tools/job_audit')
from local_excel import read_sheet  # noqa: E402
names = read_sheet(Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd'), 'BNpcName', source_columns={0})
Q = ROOT + 'data/original-client/quests/'
kb = json.load(open(Q + 'kill-bindings-e25d.json', encoding='utf-8'))['bindings']
items = [('kill-bindings-e25d', b['bnpcNameId'], b['name']) for b in kb]
items += [('spawn-groups-e25d', g['bnpcNameId'], g['tcName']) for g in json.load(open(Q + 'spawn-groups-e25d.json', encoding='utf-8'))['groups']]
items += [('definitions-e25d %d' % q['questId'], k['bnpcNameId'], k['name']) for q in json.load(open(Q + 'definitions-e25d.json', encoding='utf-8'))['quests']
          for s in q.get('steps', []) for k in s.get('kills', []) if k.get('bnpcNameId')]
items += [('data-ready-e25d %d' % q['questId'], m['bnpcNameId'], m['name']) for q in json.load(open(Q + 'data-ready-e25d.json', encoding='utf-8'))['quests']
          for g in q.get('eventEnemyGroups', []) for m in g['members']]
bad = [(w, i, n, (names.rows.get(i) or {}).get('Column0')) for w, i, n in items if (names.rows.get(i) or {}).get('Column0') != n]
dup = [k for k, v in collections.Counter((b['questId'], b['seq'], b['bnpcBaseId']) for b in kb).items() if v > 1]
print('%d names checked, %d issues, %d duplicate binding keys' % (len(items), len(bad), len(dup)))
for b in bad[:30]:
    print('  ', b)
sys.exit(1 if bad or dup else 0)
