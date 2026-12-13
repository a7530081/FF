"""Verify TC finale identifiers and transitions. Run at the repo root with python -I -B."""
from pathlib import Path
import json
import sys

sys.path.insert(0, 'work/quest-data')
import common as C


def read(path):
    return json.loads(Path(path).read_text(encoding='utf8'))


def sheet(name):
    return C.S.read(C.EXD, name, C.SCHEMAS[name])


lua = read('data/story/scenes/70058.json')
values = {k:v.get('value') for k,v in lua['defines'].items()}
scenes = {s['scene']:s['steps'] for s in lua['scenes']}
cfc, ic, zone = (sheet(n) for n in ('ContentFinderCondition','InstanceContent','TerritoryType'))
levels = sheet('Level')


def accepted(hook, seq, tail):
    return any(x.get('args') == [True] and x.get('condition','').endswith(f'== SEQ_{seq} and {tail}')
               for x in lua['hooks'][hook]['steps'])


for seq, token, finder, content, territory, minutes, scene in [
        (2,'INSTANCEDUNGEON0',16,86,1044,120,2),
        (4,'INSTANCEDUNGEON1',830,20082,1048,60,10),
        (6,'QUESTBATTLE0',867,5061,1052,60,24)]:
    assert values[token] == content == cfc[finder]['Content']
    assert cfc[finder]['TerritoryType'] == territory
    assert ic[content]['TimeLimitmin'] == minutes and ic[content]['ContentFinderCondition'] == finder
    assert cfc[finder]['ClassJobLevelRequired'] == cfc[finder]['ClassJobLevelSync'] == 50
    assert accepted('IsAcceptDirectorResult',seq,'p3 == DIRECTOR_RESULT_ID_INSTANCE_CONTENT and ... == '+token)
    method = 'YesNoQuestBattle' if seq == 6 else 'LogMessageContentOpen'
    assert any(x['method']==method and x['args'][0]=={'define':token} for x in scenes[scene])
    assert zone[territory]['Bg'] == zone[1053]['Bg']
    print(seq, finder, content, territory, cfc[finder]['Name'])

for seq, token, target in [(3,'TERRITORYTYPE0',1053),(5,'TERRITORYTYPE0',1053),(7,'TERRITORYTYPE2',212)]:
    assert values[token]==target and accepted('IsAcceptEvent',seq,
        'p3 == BASE_ID_TERRITORY_TYPE and p2 == OBJ_KIND_PC and p0:GetCurrentTerritoryType() == '+token)
assert accepted('IsAcceptEvent',6,'p3 == ACTOR5')
assert levels[9164247]['Object']==values['ACTOR5']==1039201 and levels[9164247]['Territory']==1053
markers = read('state/conversion-cache/territories/w1d5/scene/markers.json')['markers']
pops = {x['InstanceId']:x for x in markers['popRanges']}
for i, rid in enumerate((9168838,9163576,9163577,4332881)):
    row = levels[rid]
    assert values[f'POPRANGE{i}']==rid and row['Type']==40 and row['Territory']==(212 if i==3 else 1053)
    if i!=3:
        assert all(abs(row[k]-p)<0.01 for k,p in zip('XYZ',pops[rid]['matrix'][12:15]))
assert any(x['method']=='PlayStaffRoll' for x in scenes[30])
assert any(x['method']=='QuestReward' for x in scenes[36])
# Guide and companion paths independently refer to the same CFC.
dawn = C.S.read(C.EXD,'DawnContent')
objects = C.S.read(C.EXD,'EObj',rows={2002710,2002711,2012614,2002544,2012580})
groups = C.S.read(C.EXD,'ArrayEventHandler',rows={854588,854589,854623})
guides = C.S.read(C.EXD,'InstanceContentGuide')
for zone_id,site,obj,group,guide,companion,finder in [
        (147,4374399,2002710,854623,1900559,210,15),
        (147,4374400,2002711,854588,1900806,211,16),
        (1053,9168841,2012614,854589,1900807,212,830)]:
    local = read(f'data/original-client/npcs/{zone_id}.json')
    assert any(o['instanceId']==site and o['eobjBaseId']==obj for o in local['eobjs'])
    assert (levels[site]['Type'],levels[site]['Territory'],levels[site]['Object'])==(45,zone_id,obj)
    assert objects[obj]['Column9']==group and guide in groups[group].values()
    assert guides[guide]['Column0']==cfc[finder]['Content']
    assert (dawn[companion]['Column0'],dawn[companion]['Column10'])==(finder,obj)
    print('guide',site,obj,group,guide,finder)
assert 1900839 in groups[854588].values() and guides[1900839]['Column0']==20013
assert all(objects[k]['Column9']==70058 for k in (2002544,2012580))
print('OPEN: exact pop selection, scene order, encounter controllers, client transitions.')
