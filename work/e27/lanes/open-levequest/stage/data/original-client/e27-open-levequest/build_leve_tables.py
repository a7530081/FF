"""open-levequest lane: build inert leve unlock / levemete / first-slice tables (ARR, expansion 0).

Reads only existing repository data (REPO_ROOT env, default = 4 levels above the repo-relative location):
  work/lane-leves/leves.json, work/lane-leves/out/{unlock-gates,levemetes}.json   (earlier offline lane, TC sheet extracts)
  data/story/scenes/<quest>.json                                                  (static decode of the client quest Lua)
  data/original-client/npcs/<territory>.json                                      (client-layout NPC placements)
Writes next to this script. Nothing in src/ or the front reads the output.
"""
import json, os, collections, glob
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get('REPO_ROOT') or HERE.parents[2])
J = lambda p: json.loads((ROOT / p).read_text(encoding='utf8'))

leves = J('work/lane-leves/leves.json')['leves']
gates = J('work/lane-leves/out/unlock-gates.json')
mete = J('work/lane-leves/out/levemetes.json')

CITY_UNLOCK = {65756: 'gridania', 66223: 'uldah', 66229: 'limsa'}

def scene_info(q):
    p = ROOT / f'data/story/scenes/{q}.json'
    if not p.exists():
        return None
    s = json.loads(p.read_text(encoding='utf8'))
    d = s['defines']
    actors = {k: {'id': v['value'], 'name': v.get('name')} for k, v in d.items() if k.startswith('ACTOR') and 'value' in v}
    kinds = collections.Counter(st['kind'] for sc in s['scenes'] for st in sc['steps'] if st['kind'] not in ('turn', 'wait', 'animation', 'return', 'talk', 'jmp'))
    return {'nativeId': s['nativeId'], 'actors': actors,
            'glAssignment': d.get('GL_ASSIGNMENT', {}).get('value'), 'embeddedLeve': d.get('LEVE', {}).get('value'),
            'sceneKinds': dict(sorted(kinds.items())), 'sceneCount': len(s['scenes']),
            'speakers': {k: v['name'] for k, v in s.get('speakers', {}).items()}, 'tag': 'MEASURED data/story/scenes/%d.json (static decode)' % q}

# ---- npc placement from the client layout, independently of lane-leves ----
placement = {}
for f in glob.glob(str(ROOT / 'data/original-client/npcs/*.json')):
    d = json.loads(Path(f).read_text(encoding='utf8'))
    for n in d.get('npcs', []):
        placement.setdefault(n['enpcBaseId'], []).append({'territory': d['territory'], 'position': n['position'], 'layer': n.get('layer'), 'spawnPolicy': (n.get('spawn') or {}).get('policy')})

leve_by_id = {x['id']: x for x in leves}
ARR = lambda x: x['expansionByIssuingTerritory'] == 0
def rule(x): return (x.get('objective') or {}).get('rule', {}).get('name')

# ---- unlock table ----
unlock = []
seen = set()
rows = [(q['id'], q['name'], q['classJobLevel']) for g in gates['gates'] for q in g['quests'] if q['id'] in CITY_UNLOCK]
for u in gates['unlockQuestsByName']:
    if u['quest']['expansion'] == 0:
        rows.append((u['quest']['id'], u['quest']['name'], u['quest']['classJobLevel']))
byname = {u['quest']['id']: u for u in gates['unlockQuestsByName']}
for qid, name, lvl in rows:
    if qid in seen: continue
    seen.add(qid)
    e = {'questId': qid, 'name': name, 'classJobLevel': lvl, 'kind': 'city-unlock' if qid in CITY_UNLOCK else 'camp-unlock',
         'inQuestCatalog': False, 'scene': scene_info(qid)}
    if qid in CITY_UNLOCK:
        e['city'] = CITY_UNLOCK[qid]
    if qid in byname:
        u = byname[qid]
        e['previousQuests'] = sorted({p['id'] for p in u['previousQuests']})
        e['previousJoin'] = 'OPEN (any-of vs all-of not read; all three city quests are listed)'
        e['place'] = u['placeName']['name']; e['journalGenre'] = u['journalGenre']['name']
    el = (e['scene'] or {}).get('embeddedLeve')
    if el in leve_by_id:
        x = leve_by_id[el]
        e['embeddedLeve'] = {'id': el, 'name': x['name'], 'type': x['type'], 'rule': rule(x), 'classJobLevel': x['classJobLevel'], 'levemete': (x['levemete']['npc'] or {}).get('name')}
    unlock.append(e)
unlock.sort(key=lambda e: (e['kind'] != 'city-unlock', e['classJobLevel'], e['questId']))
# quest-catalog presence (index-quests / playable) is checked, not assumed
cat = (ROOT / 'data/original-client/quests/index-quests.json').read_text(encoding='utf8') + (ROOT / 'data/original-client/quests/playable.json').read_text(encoding='utf8')
for e in unlock:
    e['inQuestCatalog'] = ('"questId": %d' % e['questId'] in cat) or ('"questId":%d' % e['questId'] in cat)

# ---- levemete table (ARR, guild-leve + craft + gc handlers) ----
mt = []
for n in mete['levemetesReferencedByLeves']:
    terr = [t['territory'] for t in n['territories']]
    ls = [x for x in leves if x['levemete']['npc'] and x['levemete']['npc']['id'] == n['enpcBaseId'] and ARR(x)]
    if not ls: continue
    hs = n['handlers']
    gate_q = sorted({q['id'] for g in gates['gates'] if g['handlerId'] in [h['handlerId'] for h in hs] for q in g['quests']})
    mt.append({'enpcBaseId': n['enpcBaseId'], 'name': n['name'], 'title': n['title'], 'handlers': hs, 'gateQuests': gate_q,
               'territories': terr, 'clientLayoutPlacement': placement.get(n['enpcBaseId'], []),
               'leveCount': len(ls), 'byType': dict(collections.Counter(x['type'] for x in ls)),
               'levelRange': [min(x['classJobLevel'] for x in ls), max(x['classJobLevel'] for x in ls)]})
mt.sort(key=lambda e: e['enpcBaseId'])

# ---- ARR battle leves, Lv1-15 ----
sl = []
for x in sorted(leves, key=lambda x: x['id']):
    if x['type'] != 'battle' or not ARR(x) or x['classJobLevel'] > 15: continue
    obj = x['objective']
    slots = [{'bnpcNameId': s['bnpcName']['id'], 'bnpcName': s['bnpcName']['name'], 'baseId': s['baseId'], 'enemyLevel': s['enemyLevel'],
              'toDoNumberInvolved': s['toDoNumberInvolved'], 'appearance': s['numOfAppearance']} for s in obj['slots'] if s.get('bnpcName')]
    m = x['levemete']['npc']
    sl.append({'id': x['id'], 'name': x['name'], 'level': x['classJobLevel'], 'rule': rule(x), 'levemete': {'id': m['id'], 'name': m['name']},
               'startTerritory': x['start']['levelRow']['territory'], 'timeLimitMinutes': x['timeLimitMinutes'], 'allowanceCost': x['allowanceCost'],
               'maxDifficulty': x['maxDifficulty'], 'slots': slots,
               'class': {'BattleLeveSweep': 'kill-credit', 'BattleLeveDrop': 'kill-credit+drop-roll'}.get(rule(x), 'needs-rule-mechanics')})
tutorial = [{'leveId': i, 'name': leve_by_id[i]['name'], 'rule': rule(leve_by_id[i]), 'levemete': leve_by_id[i]['levemete']['npc']['name'],
             'startTerritory': leve_by_id[i]['start']['levelRow']['territory']} for i in (546, 566, 556)]

out = {
 'leve-unlock-table.json': {'schema': 'e27-open-levequest/unlock/1', 'note': 'ARR leve unlock quests: 3 city 挑戰理符任務 + camp 理符開放 quests; none is in the quest catalog', 'embeddedTutorialLeves': tutorial, 'quests': unlock},
 'levemete-table.json': {'schema': 'e27-open-levequest/levemete/1', 'note': 'ARR levemetes (expansion 0) with client-layout placement re-read from data/original-client/npcs', 'levemetes': mt},
 'arr-battle-leves-lv1-15.json': {'schema': 'e27-open-levequest/battle/1', 'note': 'class: kill-credit = Sweep; kill-credit+drop-roll = Drop; spawn positions are NOT in the client (no BattleNPC objects) and are not supplied', 'counts': dict(collections.Counter(s['class'] for s in sl)), 'leves': sl},
}
for k, v in out.items():
    (HERE / k).write_text(json.dumps(v, ensure_ascii=False, indent=1) + '\n', encoding='utf8')
print({k: (len(v.get('quests', v.get('levemetes', v.get('leves', []))))) for k, v in out.items()})
