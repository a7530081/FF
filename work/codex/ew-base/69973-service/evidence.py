"""Read TC tables and decode local instructions without running quest scripts."""
from pathlib import Path
import runpy,hashlib,json
here=Path(__file__).resolve().parent
work=here.parents[1]
m=runpy.run_path(str(work/'ew-base/70000-follow/verify.py'))
src=m['src']
refs=m['read'](m['HAND']/'objective-args/sources.json')
q=src.native('Quest',{69973})[69973]
t=src.params(q,'QuestParams',50,'ScriptArg')
assert (q['PreviousQuest[0]'],q['ClassJobLevel[0]'],q['IssuerStart'],q['IssuerLocation'])==(69972,87,1040152,8962237)
assert [q[f'QuestListenerParams[{i}].Listener'] for i in (0,1,2,3,4,5,6,13,25,26)]==[1040151,1040153,1040154,1040155,1040156,1040157,1040158,5010000,5020000,1040159]
assert [q[f'TodoParams[{i}].ToDoLocation[0]'] for i in range(4)]==[8962240,8962260,8962250,8962249]
expected={8962236:(8,1040151,961),8962237:(8,1040152,961),8962238:(8,1040153,961),
          8962246:(45,2012172,961),8962249:(8,1040159,961),8962250:(51,0,961),8962260:(51,0,974)}
expected.update({8962240+i:(8,1040154+i,961) for i in range(5)})
fields=('Type','Object','Territory')
actual=src.native('Level',set(expected),set(fields))
assert {i:tuple(row[k] for k in fields) for i,row in actual.items()}==expected
ref=refs['69973']
blob=(m['c'].branch.ARCHIVE/ref['raw']).read_bytes()
assert hashlib.sha256(blob).hexdigest()==ref['sha256']
ops=m['registered'](blob)
def at(scene,*pcs):
    return [ops[f'OnScene{scene:05}'][pc][3] for pc in pcs]
assert at(0,3)==['QuestOffer'] and at(1,206)==['QuestAccepted']
assert at(1,0,5)==['BindCharacter']*2 and [t[x] for x in at(1,1,6)]==[8962236,8962238]
a=ops['OnScene00004']
assert at(4,78,89,94,99)==['CreateCharacter']+['BindCharacter']*3
assert [t[x] for x in at(4,79,90,95,100)]==[1038061,8962241,8962242,8962243]
assert not any('BIND_ACTOR06' in x for x in a)
for pc,name,key,value in [(1178,'ScreenImage','SCREENIMAGE_0',999),(1189,'LogMessageContentOpen','INSTANCEDUNGEON0',82)]:
    assert a[pc:pc+5]==[('LOADK',13,name,0),('SELF',11,0,13),('LOADK',13,key,0),('GETTABLE',13,0,13),('CALL',11,3,1)]
    assert t[key]==value
assert at(26,9,15)==['PlayCutScene']*2 and [t[x] for x in at(26,10,16)]==[2682,2683]
assert at(27,51,57,62)==['QuestReward','QuestCompleted','SystemTalk'] and at(27,63)[0].endswith('SYSTEM_000_115')
assert [ops['IsAcceptEvent'][i][3] for i in (5,12,19,41,48,55,125,200,209,211,214)]==['SEQ_0','GetQuestUI8AL','GetQuestBitFlag8','SEQ_1','GetQuestUI8AL','GetQuestBitFlag8','SEQ_2','SEQ_3','GetCurrentTerritoryType','TERRITORYTYPE0','GetQuestBitFlag8']
assert t['TERRITORYTYPE0']==961
roles=runpy.run_path(str(work/'expansion-handoff/duty-objective-roles/collect_roles.py'))['collect']()
r,=[x for x in roles['rows'] if x['cfc']==787]
assert r['binding']==[69973,2,82,974] and r['candidate']==[10399,13450] and r['todo']==30
assert [(x['sub'],x['text'])for x in r['objectives']]==[(i,30300+i)for i in range(6)]
print('69973 scenes and 787 objectives OK')
