"""E25-D copy of work/e25c/tools/spawn_groups.py (E25-C step 5a); reads kill-bindings.json incl. the E25-D rows, writes spawn-groups-e25d.json (spawn-groups-e25c.json stays as installed): quest spawn groups from verified placements (Level rows the Quest sheet names), for the in-scope 2.0 / class quests.

Each kill listener of a quest step that carries a Level row (records steps[].kill[].layoutLevelRowDetail: TC Level sheet, Type 9 = BNpc,
Object = BNpcBase) and a BNpcName (records binding or data/original-client/quests/kill-bindings.json) becomes one placement of a group
(questId, seq, BNpcName).  ToDo-255 listeners are event enemies (spawned by the quest); the others are counted kills whose quest row
places them.  Names are TC BNpcName column 0 verbatim.  Output: data/original-client/quests/spawn-groups-e25c.json (atomic)."""
import collections, json, math, os, re, sys
from pathlib import Path
ROOT = str(Path(__file__).resolve().parents[3])
sys.path.insert(0, ROOT + '/tools/job_audit')
from local_excel import read_sheet  # noqa: E402

tables = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
names = read_sheet(tables, 'BNpcName', source_columns={0})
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
            binding = bind.get((q, st.get('seq'), k.get('bnpcBaseId'))) or {}
            # E4 identifies the displayed name only. Flattened kill records do not
            # prove exact per-instance spawn membership or the trigger for these groups.
            placement_name = None if binding.get('rule') == 'IC-E25D-KILL-E4' else binding.get('bnpcNameId')
            nid = k.get('bnpcNameId') or placement_name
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

# Only these counted groups were audited against both Quest listener slots and
# the positive IsAcceptEvent branches. Recheck their identity before publishing.
audited = {
    (65797, 1): (1245, 141, {3976825, 3976826}),
    (65798, 1): (1244, 145, {3982631, 3982632}),
    (65824, 1): (1245, 141, {3976825, 3976826}),
    (65843, 1): (187, 141, {3785130, 3785131, 3785134}),
    (65917, 1): (12, 148, {3838969, 3838970}),
    (65977, 3): (294, 153, {3876179}),
    (65977, 5): (294, 153, {3876180}),
}
level_ids = set().union(*(entry[2] for entry in audited.values()))
levels = read_sheet(tables, 'Level', Path(ROOT) / 'tools/engine_route/town_schemas', row_ids=level_ids)
for (qid, seq), (base, territory, expected) in audited.items():
    matches = [g for (q, s, _), g in groups.items() if (q, s) == (qid, seq)
               and g['kind'] == 'quest-placed kill' and g['territoryId'] == territory
               and {p['bnpcBaseId'] for p in g['placements']} == {base}]
    if len(matches) != 1:
        raise ValueError(f'Quest {qid}/{seq}: expected one ordinary group for base {base}')
    scene = json.loads((Path(ROOT) / f'data/story/scenes/{qid}.json').read_bytes())
    positive = set()
    for step in scene['hooks']['IsAcceptEvent']['steps']:
        branch = re.fullmatch(rf'p1:GetQuestSequence\(p0:GetQuestId\(\)\) == SEQ_{seq} and (?:.* and )?p4 == (ENEMY\d+)', step.get('condition', ''))
        if step['args'] == [True] and branch:
            positive.add(scene['defines'][branch[1]]['value'])
    slots = {}
    for step in records[str(qid)]['steps']:
        if step.get('seq') != seq:
            continue
        for kill in step.get('kill', []):
            if kill['bnpcBaseId'] != base:
                continue
            for slot in kill['rawListenerRows']:
                if (slot['listener'], slot['conditionType'], slot['actorSpawnSeq']) != (base, 3, seq):
                    continue
                row_id = slot['conditionValue']
                if slots.setdefault(row_id, slot) != slot:
                    raise ValueError(f'Quest {qid}/{seq}: conflicting source slots for Level {row_id}')
    if set(slots) != expected or positive != expected:
        raise ValueError(f'Quest {qid}/{seq}: native script or listener membership changed')
    members = []
    for row_id, slot in sorted(slots.items()):
        row = levels.rows[row_id]
        if (row['Type'], row['Object'], row['Territory']) != (9, base, territory) or not all(
                math.isfinite(row[key]) for key in ('X','Y','Z','Yaw','Radius')):
            raise ValueError(f'Quest {qid}/{seq}: incompatible native Level {row_id}')
        members.append(dict(levelRow=row_id, bnpcBaseId=base, position=[round(row[k], 3) for k in ('X','Y','Z')],
                            yaw=round(row['Yaw'], 4), radius=round(row['Radius'], 3), mapId=row['Map'],
                            spawnAtSeq=[seq], despawnAtSeq=[slot['actorDespawnSeq']],
                            evidence=f'client-sheet Level row {row_id} (Type 9, Object = BNpcBase {base}) named by the Quest listener row'))
    matches[0]['placements'] = members

doc = dict(schema='e25c-quest-spawn-groups/1', generatedBy='work/e25d/tools/spawn_groups_e25d.py', groups=list(groups.values()), unnamedPlacements=unnamed)
tmp = ROOT + '/data/original-client/quests/spawn-groups-e25d.json.tmp'
json.dump(doc, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
os.replace(tmp, ROOT + '/data/original-client/quests/spawn-groups-e25d.json')
print('groups', len(groups), 'placements', sum(len(g['placements']) for g in groups.values()), 'unnamed placements', len(unnamed),
      collections.Counter(g['kind'] for g in groups.values()))
