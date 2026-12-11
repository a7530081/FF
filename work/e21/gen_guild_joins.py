"""E21: add the 8 other class-guild join quests to data/original-client/quests/playable.json, shaped like 65719 (THM).
Sources: data/original-client/quests/class-*.json (client-sheet issuer/levelRow/position/nativeId/name), guild-join-results.json
(client-lua-static join result per class), scenes/<id>.json (scene map file). The join answer is read per quest by
event_flow.guild_join_result. Dispatch (scene 0 on Talk) is INFERRED exactly as for 65719. Run: python -B work/e21/gen_guild_joins.py"""
import copy, glob, json, os, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
Q = os.path.join(ROOT, 'data', 'original-client', 'quests')
CLASS_ID = {'GLA': 1, 'PGL': 2, 'MRD': 3, 'LNC': 4, 'ARC': 5, 'CNJ': 6, 'THM': 7, 'ACN': 26, 'ROG': 29}
GROUP = {'GLA': 'class:GLA-PLD', 'PGL': 'class:PGL-MNK', 'MRD': 'class:MRD-WAR', 'LNC': 'class:LNC-DRG', 'ARC': 'class:ARC-BRD',
         'CNJ': 'class:CNJ-WHM', 'ACN': 'class:ACN-SMN-SCH', 'ROG': 'class:ROG-NIN'}

playable_path = os.path.join(Q, 'playable.json')
pl = json.load(open(playable_path, encoding='utf-8'))
have = {q['questId'] for q in pl['quests']}
tmpl = next(q for q in pl['quests'] if q['questId'] == 65719)
gj = json.load(open(os.path.join(Q, 'guild-join-results.json'), encoding='utf-8'))['classes']
records = {}
for f in glob.glob(os.path.join(Q, 'class-*.json')):
    d = json.load(open(f, encoding='utf-8'))
    for q in (d.get('quests', d) if isinstance(d, dict) else d):
        records[q['questId']] = q
added = []
for cls, row in sorted(gj.items()):
    qid = int(row['questId'])
    if cls == 'THM' or qid in have:
        continue
    rec = records.get(qid)
    if rec is None or not os.path.exists(os.path.join(Q, 'scenes', '%d.json' % qid)):
        print('skip', cls, qid, 'no class record or scene file'); continue
    iss = rec['issuer']
    npc = dict(enpcBaseId=iss['id'], name=iss['name'], territoryId=iss['territoryId'], levelRow=iss['levelId'],
               position=[round(v, 3) for v in iss['position']], evidence='client-sheet')
    q = copy.deepcopy(tmpl)
    q.update(questId=qid, name=rec['name'], nativeId=rec['nativeId'], level=rec.get('level', 1), groups=[GROUP[cls]],
             sceneMapFile='scenes/%d.json' % qid, order=len(pl['quests']) + len(added))
    q['requirements']['classJobUnlock'] = CLASS_ID[cls]
    q['issuer'] = dict(npc)
    q['receiver'] = dict(npc, evidence='INFERRED')
    st = q['steps'][0]
    st['targetEnpc'] = [dict(npc)]
    st['interactions'][0]['actorId'] = iss['id']; st['interactions'][0]['actorName'] = iss['name']
    q['generatedBy'] = 'work/e21/gen_guild_joins.py (E21): shape of 65719; join result %d from guild-join-results.json (client-lua-static); dispatch INFERRED' % \
        next(int(__import__('re').search(r'"result":\s*(\d+)', r['args']).group(1)) for r in row['sceneReturns'] if '"result"' in (r['args'] or ''))
    added.append(q)
if '--write' in sys.argv:
    pl['quests'].extend(added)
    json.dump(pl, open(playable_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('added' if '--write' in sys.argv else 'would add', [(q['questId'], q['issuer']['territoryId'], q['issuer']['enpcBaseId']) for q in added], 'total', len(pl['quests']))
