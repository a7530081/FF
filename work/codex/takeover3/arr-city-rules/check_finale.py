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
print('OPEN: exact pop selection, scene order, encounter controllers, client transitions.')
