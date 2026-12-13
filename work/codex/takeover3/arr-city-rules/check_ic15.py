"""Read-only IC15 joins. Run from the project root with python -I -B."""
import json
from pathlib import Path
import sys

sys.path.insert(0, 'work/quest-data')
import common as C


def read(name):
    return json.loads(Path(name).read_text(encoding='utf8'))


def sheet(name):
    return C.S.read(C.EXD, name, C.SCHEMAS[name])


data = Path('data/original-client')
quest = next(x for x in read(data/'quests/definitions-e25d.json')['quests'] if x['questId']==69409)
assert quest['requirements']['previous']==[69408]
assert [(s['seq'],s['type']) for s in quest['steps']]==[(0,'accept'),(1,'talk'),(2,'instance-entry'),(255,'report')]
assert [(i['cfcId'],i['territoryId']) for i in quest['instances']]==[(15,1043)]
lua = read('data/story/scenes/69409.json')
assert lua['defines']['INSTANCEDUNGEON0']['value']==15
assert any(x['method']=='LogMessageContentOpen' and x['args']==[{'define':'INSTANCEDUNGEON0'}]
           for x in lua['scenes'][3]['steps'])
refusal, success = lua['hooks']['IsAcceptDirectorResult']['steps'][:2]
assert refusal['args']==[False] and 'GetQuestBitFlag8' in refusal['condition']
assert success['args']==[True] and all(x in success['condition'] for x in
    ('== SEQ_2', '== DIRECTOR_RESULT_ID_INSTANCE_CONTENT', '== INSTANCEDUNGEON0'))
cfc, ic, zone = sheet('ContentFinderCondition')[15], sheet('InstanceContent')[15], sheet('TerritoryType')[1043]
assert cfc['Content']==ic['ContentFinderCondition']==zone['ContentFinderCondition']==15
assert (cfc['TerritoryType'],cfc['ClassJobLevelRequired'],cfc['ClassJobLevelSync'],ic['TimeLimitmin'])==(1043,50,50,90)
assert ic['InstanceContentTextDataObjectiveStart']<=33505<=ic['InstanceContentTextDataObjectiveEnd']
objective = C.S.read(C.EXD,'InstanceContentTextData',rows={33505})[33505]['Column0']
names = C.S.read(C.EXD,'BNpcName',Path('state/test-work/story-schemas/BNpcName.yml'),rows={557,2116,2118,10290})
assert all(objective[2:] in names[k]['Singular'] for k in (2118,10290))
layout = read(data/'spawns/encounters/1043.json')
legacy = {point['instanceId']:(group['bnpcBase']['value'],point['position'])
          for group in layout['ambient'] if group['bnpcName']['id']['value']==2118 for point in group['points']}
assert {i:b for i,(b,p) in legacy.items()}=={4302710:1438,4249676:2027}
assert legacy[4302710][1]==legacy[4249676][1]
# Adapted encounter rule. Verify the legacy placement independently of any model match.
bases = C.S.read(C.EXD,'BNpcBase',Path('state/test-work/story-schemas/BNpcBase.yml'),
                 rows={1882,1883,1438,2027,14542})
for site,base,name,rank,layer in [(4248226,1882,557,6,'mboss_02'),(4248840,1883,2116,6,'mboss_03'),
                                  (4302710,1438,2118,2,'boss'),(4249676,2027,2118,6,'boss')]:
    group, = [g for g in layout['ambient'] for p in g['points'] if p['instanceId']==site]
    point, = [p for p in group['points'] if p['instanceId']==site]
    assert group['bnpcBase']['value']==base and group['bnpcName']['id']['value']==name
    assert point['layer']=='LVD_bnpc_'+layer and bases[base]['Rank']==rank
    assert group['bnpcName']['tcName']['value']==names[name]['Singular']
    print('legacy',site,base,name,names[name]['Singular'],rank)
def appearance(base):
    return tuple(bases[base][k] for k in ('BNpcCustomize','NpcEquip','Rank'))
assert appearance(14542)==appearance(1438)==(293,595,2)
assert appearance(2027)==(293,725,6)
assert [bases[k]['ModelChara'] for k in (14542,1438,2027)]==[3592,545,0]
# Local LGB markers, not Level rows. The old Y is on the lower collision surface.
scene = read('state/conversion-cache/territories/w1d4/scene/markers.json')['markers']
for kind,site in [('popRanges',9090008),('eventObjects',9088365),('eventRanges',9090011)]:
    marker, = [x for x in scene[kind] if x['InstanceId']==site]
    assert marker['layer']=='LVD_zone_01_remake'
    x,y,z = marker['position']
    assert abs(y-72)<.01 and -110<x<-80 and -38<z<-29
assert 1.5 < 72-legacy[4302710][1][1] < 2
print('IC15 parade floor: three remake markers Y=72, legacy Y=',legacy[4302710][1][1])
contract = read(data/'duties/result-contracts/15.json')
assert (contract['quest'],contract['territory'],contract['clearSequence'])==(69409,1043,[2])
assert contract['finalDeathBinding'] is None
print(cfc['Name'],objective,legacy)
print('OPEN: neither identical coordinates nor a name match establish a terminal death.')
