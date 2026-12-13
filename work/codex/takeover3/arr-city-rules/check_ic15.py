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
names = C.S.read(C.EXD,'BNpcName',Path('state/test-work/story-schemas/BNpcName.yml'),rows={2118,10290})
assert all(objective[2:] in names[k]['Singular'] for k in (2118,10290))
layout = read(data/'spawns/encounters/1043.json')
legacy = {point['instanceId']:(group['bnpcBase']['value'],point['position'])
          for group in layout['ambient'] if group['bnpcName']['id']['value']==2118 for point in group['points']}
assert {i:b for i,(b,p) in legacy.items()}=={4302710:1438,4249676:2027}
assert legacy[4302710][1]==legacy[4249676][1]
contract = read(data/'duties/result-contracts/15.json')
assert (contract['quest'],contract['territory'],contract['clearSequence'])==(69409,1043,[2])
assert contract['finalDeathBinding'] is None
print(cfc['Name'],objective,legacy)
print('OPEN: neither identical coordinates nor a name match establish a terminal death.')
