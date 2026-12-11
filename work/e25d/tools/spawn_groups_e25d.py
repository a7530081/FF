"""E25-D copy of work/e25c/tools/spawn_groups.py (E25-C step 5a); reads kill-bindings.json incl. the E25-D rows, writes spawn-groups-e25d.json (spawn-groups-e25c.json stays as installed): quest spawn groups from verified placements (Level rows the Quest sheet names), for the in-scope 2.0 / class quests.

Each kill listener of a quest step that carries a Level row (records steps[].kill[].layoutLevelRowDetail: TC Level sheet, Type 9 = BNpc,
Object = BNpcBase) and a BNpcName (records binding or data/original-client/quests/kill-bindings.json) becomes one placement of a group
(questId, seq, BNpcName).  ToDo-255 listeners are event enemies (spawned by the quest); the others are counted kills whose quest row
places them.  Names are TC BNpcName column 0 verbatim.  Output: data/original-client/quests/spawn-groups-e25c.json (atomic)."""
import json, os, sys, collections
from pathlib import Path
ROOT = 'D:/Download/remake'
sys.path.insert(0, ROOT + '/tools/job_audit')
from local_excel import read_sheet  # noqa: E402

names = read_sheet(Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd'), 'BNpcName', source_columns={0})
records = json.load(open(ROOT + '/work/quest-data/cache/records.json', encoding='utf-8'))
scope = {r['questId'] for r in json.load(open(ROOT + '/work/e25c/out/coverage-base.json', encoding='utf-8'))['quests']}
kb = json.load(open(ROOT + '/data/original-client/quests/kill-bindings.json', encoding='utf-8'))
bind = {(b['questId'], b['seq'], b['bnpcBaseId']): b for b in kb['bindings']}
groups = collections.OrderedDict(); unnamed = []
for q in sorted(scope):
    r = records.get(str(q))
    for st in (r or {}).get('steps', []):
        for k in st.get('kill') or []:
            det = k.get('layoutLevelRowDetail')
            if not det:
                continue
            nid = k.get('bnpcNameId') or (bind.get((q, st.get('seq'), k.get('bnpcBaseId'))) or {}).get('bnpcNameId')
            if not nid:
                unnamed.append(dict(questId=q, seq=st.get('seq'), bnpcBaseId=k.get('bnpcBaseId'), levelRow=k.get('layoutLevelRow')))
                continue
            key = (q, st.get('seq'), nid)
            g = groups.setdefault(key, dict(questId=q, quest=r['name'], seq=st.get('seq'), bnpcNameId=nid, tcName=(names.rows.get(nid) or {}).get('Column0'),
                                            territoryId=det['territoryId'], kind='event-enemy' if k.get('todoIndex') == 255 else 'quest-placed kill',
                                            nameEvidence=k.get('bnpcNameLabel') or (bind.get((q, st.get('seq'), k.get('bnpcBaseId'))) or {}).get('evidence'),
                                            placements=[]))
            g['placements'].append(dict(levelRow=det['levelId'], bnpcBaseId=k.get('bnpcBaseId'), position=det['position'], yaw=det.get('yaw'), radius=det.get('radius'),
                                        mapId=det.get('mapId'), spawnAtSeq=[x.get('actorSpawnSeq') for x in k.get('rawListenerRows') or []],
                                        despawnAtSeq=[x.get('actorDespawnSeq') for x in k.get('rawListenerRows') or []],
                                        evidence='client-sheet Level row %d (Type %s, Object = BNpcBase %s) named by the Quest listener row' % (det['levelId'], det.get('levelType'), det.get('object'))))
doc = dict(schema='e25c-quest-spawn-groups/1', generatedBy='work/e25d/tools/spawn_groups_e25d.py', groups=list(groups.values()), unnamedPlacements=unnamed)
tmp = ROOT + '/data/original-client/quests/spawn-groups-e25d.json.tmp'
json.dump(doc, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
os.replace(tmp, ROOT + '/data/original-client/quests/spawn-groups-e25d.json')
print('groups', len(groups), 'placements', sum(len(g['placements']) for g in groups.values()), 'unnamed placements', len(unnamed),
      collections.Counter(g['kind'] for g in groups.values()))
