"""Checker for the open-levequest tables. Run: REPO_ROOT=<repo> python -I -B -X utf8 check_open_levequest.py (after build_leve_tables.py)."""
import json, os, sys, glob, collections
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get('REPO_ROOT') or HERE.parents[2])
L = lambda n: json.loads((HERE / n).read_text(encoding='utf8'))
R = lambda p: json.loads((ROOT / p).read_text(encoding='utf8'))
fails = []; n = 0
def ok(c, m):
    global n; n += 1
    if not c: fails.append(m)
u = L('leve-unlock-table.json'); m = L('levemete-table.json'); b = L('arr-battle-leves-lv1-15.json')
reg = L('register.json')
# 1 city unlock quests: names, speakers vs ENpcResident names re-read from the npc layout, handler rows
names = {}
for f in glob.glob(str(ROOT / 'data/original-client/npcs/*.json')):
    for x in json.loads(Path(f).read_text(encoding='utf8')).get('npcs', []): names[x['enpcBaseId']] = x['name']
city = [q for q in u['quests'] if q['kind'] == 'city-unlock']
ok(sorted(q['questId'] for q in city) == [65756, 66223, 66229], 'three city unlock quests')
for q in city:
    ok(q['name'] == '挑戰理符任務' and q['classJobLevel'] == 10, f'{q["questId"]} name/level')
    sc = q['scene']; ok(sc is not None and sc['embeddedLeve'] and sc['glAssignment'], f'{q["questId"]} scene defines')
    for k, a in sc['actors'].items():
        if a['id'] in names: ok(names[a['id']] == a['name'], f'{q["questId"]} actor {a["id"]} name {a["name"]} != layout {names[a["id"]]}')
    ok(q['embeddedLeve']['classJobLevel'] == 10 and q['embeddedLeve']['type'] == 'battle', f'{q["questId"]} embedded leve')
    ok(q['inQuestCatalog'] is False, f'{q["questId"]} unexpectedly in the quest catalog; re-evaluate this lane')
ok(all(q['kind'] == 'city-unlock' or set(q['previousQuests']) == {65756, 66223, 66229} for q in u['quests']), 'camp quests list the three city quests')
ok(len(u['quests']) == 16, 'unlock count 16')
# 2 levemetes: placement re-read independently, handler class from the id's high 16 bits
for x in m['levemetes']:
    for h in x['handlers']:
        ok(h['handlerId'] >> 16 in (0x6, 0xC, 0xE), f'{x["name"]} handler class')
    if x['clientLayoutPlacement']:
        ok(x['clientLayoutPlacement'][0]['territory'] in x['territories'], f'{x["name"]} placement territory')
        ok(names.get(x['enpcBaseId']) == x['name'], f'{x["name"]} name vs layout')
ok(sum(1 for x in m['levemetes'] if not x['clientLayoutPlacement']) == 2, 'exactly 2 unplaced ARR levemetes (1003888, 1003889)')
# 3 battle leves
ok(len(b['leves']) == 88, '88 ARR battle leves Lv1-15')
ok(b['counts'] == {'kill-credit': 11, 'kill-credit+drop-roll': 10, 'needs-rule-mechanics': 67}, 'class counts ' + str(b['counts']))
bn = R('data/original-client/index-by-bnpcname.json') if (ROOT / 'data/original-client/index-by-bnpcname.json').exists() else None
for l in b['leves']:
    ok(l['slots'] and all(s['bnpcName'] for s in l['slots']), f'leve {l["id"]} slots named')
    ok(l['timeLimitMinutes'] == 20 and l['level'] <= 15, f'leve {l["id"]} basic fields')
ids = [l['id'] for l in b['leves']]; ok(len(set(ids)) == len(ids), 'unique ids')
# 4 register is inert
ok(reg.get('enabled') is False and reg.get('capabilities') == [], 'register inert')
print('OK' if not fails else 'FAIL', n, 'checks'); [print(' -', f) for f in fails]
sys.exit(1 if fails else 0)
