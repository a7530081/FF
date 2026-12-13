"""Read-only TC cross-check. Run from repository root with python -I -B."""
from pathlib import Path
import json
import struct
import sys

sys.path.insert(0, 'work/quest-data')
import common as C


def sheet(name):
    return C.S.read(C.EXD, name, C.SCHEMAS[name])


def read(path):
    return json.loads(Path(path).read_text(encoding='utf8'))


def managed_groups(row):
    name = 'ContentDirectorManagedSG'
    fixed, columns, pages, _ = C.S.named_columns(C.EXD, name, None)
    assert fixed == 8 and pages == [0] and columns[0][1:3] == (6, 0)
    raw = (C.EXD / (name + '_0.exd')).read_bytes()
    length, = struct.unpack_from('>I', raw, 8)
    offset = dict(struct.iter_unpack('>II', raw[32:32+length]))[row]
    size, n = struct.unpack_from('>IH', raw, offset)
    assert size >= n * (fixed + 2) and offset + 6 + size <= len(raw)
    return [struct.unpack_from('>HI', raw, offset + 6 + i * (fixed + 2))[1] for i in range(n)]


cfc = sheet('ContentFinderCondition')[865]
ic = sheet('InstanceContent')[5060]
tt = sheet('TerritoryType')
assert (cfc['Content'], cfc['TerritoryType'], cfc['ClassJobLevelRequired'], cfc['ClassJobLevelSync']) == (5060, 1049, 49, 50)
assert ic['ContentFinderCondition'] == tt[1049]['ContentFinderCondition'] == 865 and ic['TimeLimitmin'] == 60
assert tt[1049]['Bg'] == tt[140]['Bg'] == 'ffxiv/wil_w1/fld/w1f1/level/w1f1'
lua = read('data/story/scenes/70057.json')
defines = {k: v.get('value') for k, v in lua['defines'].items()}
assert [defines[k] for k in ('TERRITORYTYPE0','TERRITORYTYPE1','EOBJECT0','QUESTBATTLE0')] == [1049,140,2002252,5060]
for hook, terms in [('IsAcceptDirectorResult', ('SEQ_3','DIRECTOR_RESULT_ID_INSTANCE_CONTENT','QUESTBATTLE0')),
                    ('IsAcceptEvent', ('SEQ_3','p3 == EOBJECT0')),
                    ('IsAcceptEvent', ('SEQ_4','p0:GetCurrentTerritoryType() == TERRITORYTYPE1'))]:
    assert any(s.get('args') == [True] and all(t in s.get('condition','') for t in terms)
               for s in lua['hooks'][hook]['steps'])
levels = sheet('Level')
assert (levels[4301817]['Object'],levels[4301817]['Territory']) == (2002252,140)
print('Level rows in 1049:', sum(r['Territory']==1049 for r in levels.values()))
markers = read('state/conversion-cache/territories/w1f1/scene/markers.json')['markers']
ids = managed_groups(ic['ContentDirectorManagedSG'])
assert set(ids) == {9089613,9082550,9081935}
for group in ids:
    layer = 265384 if group == 9081935 else 265386
    found = [m for batch in markers.values() for m in batch if f'/planmap.lgb/{layer}/{group}/' in m['id']]
    assert found and all(abs(m['matrix'][12]+689)<0.01 and abs(m['matrix'][14]+815)<0.01 for m in found)
    print(group, len(found), sorted({m['type'] for m in found}), found[0]['matrix'][12:15])
assert (ic['InstanceContentTextDataObjectiveStart'],ic['InstanceContentTextDataObjectiveEnd']) == (33400,33429)
objectives = C.S.read(C.EXD,'InstanceContentTextData',rows={33420,33421,33422})
names = C.S.read(C.EXD,'BNpcName',Path('state/test-work/story-schemas/BNpcName.yml'),rows={2160,10292})
for row in (33420,33421,33422):
    text = objectives[row]['Column0']
    assert (names[2160]['Singular'] in text) == (row != 33421)
    print(row, text)
# Appearance cross-check only. Neither matching appearance nor nearby row IDs
# prove which combat actor the instance director places.
residents = sheet('ENpcResident')
short_name = names[2160]['Singular'].split('・')[0]
actors = {k for k, v in residents.items() if v.get('Singular') == short_name}
assert actors == {1003833, 1042967}
appearance = C.S.read(C.EXD, 'ENpcBase', Path('tools/engine_route/town_schemas/ENpcBase.yml'), rows=actors)
assert {v['NpcEquip'] for v in appearance.values()} == {596}
base = C.S.read(C.EXD, 'BNpcBase', Path('state/test-work/story-schemas/BNpcBase.yml'))
candidates = {k for k, v in base.items() if v['NpcEquip'] == 596}
assert candidates == {1439, 12051}
for k in sorted(candidates):
    row = base[k]
    assert (row['ModelChara'], row['BNpcCustomize']) == (546, 294)
    placements = [r for r,v in levels.items() if v['Type']==9 and v['Object']==k]
    print('Appearance candidate only:', k, 'rank', row['Rank'], 'Level placements', placements)
    assert not placements
# One shared replay fixture. Verify the exact evidence for every inferred join.
fixture = read('work/codex/takeover3/arr-city-rules/70057-isolated.json')
steps = {s['seq']:s for s in fixture['steps']}
scenes = {s['scene']:s['steps'] for s in lua['scenes']}
assert fixture['questId']==70057 and fixture['trial']['order']=='INFERRED'
assert steps[2]['targetEnpc'][0]['enpcBaseId']==defines['ACTOR2']==1006633
assert steps[2]['interactions'][0]['headScene']==3
obj, = steps[3]['targetEobj']
assert (obj['territoryId'],obj['levelRow'],obj['eobjId'])==(140,4301817,2002252)
assert steps[3]['type']=='quest-battle' and steps[3]['questBattleId']==5060
prompt, = steps[3]['interactions']
assert prompt['actorId']==obj['eobjId'] and not prompt['completesStep']
assert prompt['startsQuestBattle']['questBattleId']==defines['QUESTBATTLE0']
assert prompt['headScene']==steps[3]['scenes'][0]['scene']==7
assert [(i,t['args']) for i,seq in scenes.items() for t in seq if t['method']=='YesNoQuestBattle']==[(7,[{'define':'QUESTBATTLE0'},True])]
assert any(t['kind']=='scene_end' and '< 49' in t.get('condition','') for t in scenes[7])
assert any(t['kind']=='scene_end' and '== false' in t.get('condition','') for t in scenes[7])
for i in [9,10]:
    assert [t['speakerKey'] for t in scenes[i] if t['kind']=='talk']==['ADALBERT']
assert steps[4]['type']=='enter-area' and steps[4]['arrivalTerritory']==140
assert [s['scene'] for s in steps[4]['scenes']]==[11]
for i,expected in [(8,[262]),(11,[294,264])]:
    assert [defines[t['args'][0]['define']] for t in scenes[i] if t['kind']=='cutscene']==expected
    for clip in expected:
        doc=read(f'data/story/cutscenes/{clip}.json')
        assert 70057 in doc['playedByQuests'] and doc['level']==[tt[1044 if clip==264 else 140]['Bg']]
print('70057 isolated prompt 7, content 8, inferred return 11. Cutscene 264 background does not change the arrival territory.')
print('OPEN: encounter scripts, actors, spawn points, timing, live scene order. SG is not a spawn.')
