"""Print the gate table of exp-route.json (lane helper). Usage: report.py [class ...] [--run plain-server]"""
import json, sys
from pathlib import Path
d = json.load(open(Path(__file__).parent / 'stage/data/original-client/progression/e27-blk-exp-route/exp-route.json', encoding='utf-8'))
args = [a for a in sys.argv[1:] if not a.startswith('--')]
runs = [a.split('=', 1)[1] for a in sys.argv[1:] if a.startswith('--run=')] or ['plain-server', 'remedy-server']
for lab in args or d['classes']:
    c = d['classes'][lab]
    for run in runs:
        r = c['runs'][run]
        print(f"## {lab} {run}: end Lv{r['endLevel']} totals {r['totals']}")
        for g in r['gates']:
            if g['kind'] != 'level': print('   ', g); continue
            nb = g['nearby'] or {}
            grp = '; '.join(f"{x['tcName']}({x['bnpcNameId']}) Lv{x['monsterLevel']} {x['distanceM']}m x3:{x['killsToClose']['x3']} x1:{x['killsToClose']['x1']}" for x in nb.get('groups', []))
            ch = g.get('chosen', '-'); op = g.get('options', {})
            ops = ' '.join(f"{k}:{v['activities']}a/{v['residualKills']}k" for k, v in op.items())
            print(f"  Lv{g['atLevel']}->{g['needLevel']} {g['blockedQuest']} {g['blockedName']} ({g['blockedKind']}) def {g['deficitCareer']} stall {g['stall']} | T{nb.get('territory')} {nb.get('placeName')} | {grp} | fates {len(g['fates'])} leves {len(g['leves'])} | {ch} {ops}")
