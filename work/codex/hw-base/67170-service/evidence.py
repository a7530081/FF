"""Read TC tables and decode local instructions without running quest scripts."""
from pathlib import Path
import runpy,hashlib,json
here=Path(__file__).resolve().parent
work=here.parents[1]
m=runpy.run_path(str(work/'ew-base/70000-follow/verify.py'))
src=m['src']
refs=m['read'](m['HAND']/'objective-args/sources.json')
q=src.native('Quest',{67170})[67170]
t=src.params(q,'QuestParams',50,'ScriptArg')
assert q['IssuerLocation']==5852736 and q['IssuerStart']==1012589
assert [q[f'QuestListenerParams[{i}].Listener'] for i in (0,1,2,3,5,11,12)]==[1013168,1012745,1013169,1013170,5010000,5020000,1012746]
assert [q[f'TodoParams[{i}].ToDoLocation[0]'] for i in range(4)]==[5860757,5883641,10189408,5860776]
expected={5852736:(8,1012589,418),5860757:(8,1013168,418),5860758:(8,1013169,418),5860759:(8,1013170,418),5860756:(8,1012745,418),5860760:(45,2005463,418),5883641:(51,0,1065),5860775:(40,0,400),10189408:(51,0,400),5860776:(8,1012746,400)}
fields=('Type','Object','Territory')
actual=src.native("Level",set(expected),set(fields))
assert {i:tuple(row[k] for k in fields) for i,row in actual.items()}==expected
ref=refs['67170']
blob=(m['c'].branch.ARCHIVE/ref['raw']).read_bytes()
assert hashlib.sha256(blob).hexdigest()==ref['sha256']
ops=m['registered'](blob)
def at(scene,*pcs):
    return [ops[f'OnScene{scene:05}'][pc][3] for pc in pcs]
assert at(0,3)==['QuestOffer'] and at(1,41)==['QuestAccepted']
assert at(2,0,3,6)==['BindCharacter']*3 and [t[x] for x in at(2,1,4,7)]==[5860758,5860759,5860756]
assert at(3,4,32,40)==['PlayCutScene','ScreenImage','LogMessageContentOpen']
assert [t[x[3]] for x in ops['OnScene00003'] if x[3] in t]==[945,307,39]
assert at(13,2,8,14,20,26)==['PlayCutScene']*5 and [t[x] for x in at(13,3,9,15,21,27)]==[838,839,840,841,842]
assert at(14,21,27)==['QuestReward','QuestCompleted']
a=ops['IsAcceptEvent']
assert [a[i][3] for i in (5,8,12,19,92,95,98,101,103,106)]==['SEQ_1','ACTOR1','GetQuestUI8AL','GetQuestBitFlag8','SEQ_3','BASE_ID_TERRITORY_TYPE','OBJ_KIND_PC','GetCurrentTerritoryType','TERRITORYTYPE0','GetQuestBitFlag8']
assert a[11]==('LOADK',7,1,0) and a[15]==('LE',0,7,8) and a[21][2]==a[108][2]==1
assert t['TERRITORYTYPE0']==400 and t['POPRANGE0']==5860775
assert [ops['IsAcceptDirectorResult'][pc][3] for pc in (6,11,14,17)]==['SEQ_2','DIRECTOR_RESULT_ID_INSTANCE_CONTENT','INSTANCEDUNGEON0','GetQuestBitFlag8']
print('67170 TC evidence OK')
