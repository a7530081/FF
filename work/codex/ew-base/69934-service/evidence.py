"""Read TC tables and decode local instructions without running quest scripts."""
from pathlib import Path
import runpy,hashlib,json
here=Path(__file__).resolve().parent
work=here.parents[1]
m=runpy.run_path(str(work/'ew-base/70000-follow/verify.py'))
src=m['src']
refs=m['read'](m['HAND']/'objective-args/sources.json')
rows=src.native('Quest',{69934,69935})
q=rows[69934]
t=src.params(q,'QuestParams',50,'ScriptArg')
assert [(rows[n]['PreviousQuest[0]'],rows[n]['ClassJobLevel[0]'],rows[n]['IssuerStart'],rows[n]['IssuerLocation']) for n in (69934,69935)]==[(69933,83,1039987,8951784),(69934,84,1039989,8952027)]
assert [q[f'QuestListenerParams[{i}].Listener'] for i in range(5)]==[1039987,5010000,1039988,5020000,1039989]
assert [q[f'TodoParams[{i}].ToDoLocation[0]'] for i in range(4)]==[8951784,9036730,8952030,8952027]
expected={8951784:(8,1039987,959),8951999:(5,0,959),8981081:(45,2012122,1028),9036730:(51,0,992),8952030:(51,0,959),8952027:(8,1039989,959),8952019:(40,0,959),8981083:(40,0,1028)}
fields=('Type','Object','Territory')
actual=src.native('Level',set(expected),set(fields))
assert {i:tuple(row[k] for k in fields) for i,row in actual.items()}==expected
def load(n):
    ref=refs[str(n)]
    blob=(m['c'].branch.ARCHIVE/ref['raw']).read_bytes()
    assert hashlib.sha256(blob).hexdigest()==ref['sha256']
    return m['registered'](blob)
ops=load(69934)
def at(scene,*pcs):
    return [ops[f'OnScene{scene:05}'][pc][3] for pc in pcs]
assert at(0,3)==['QuestOffer'] and at(1,52)==['QuestAccepted']
assert at(2,0,5)==['YesNo','CancelEventScene']
assert at(3,0,3,6,12,18,21,33)==['SetMount','SetFlying','PathMove','InvisibleStandCharacter','WaitForPathMove','PathMove','WaitForPathMove']
assert [t[key] for key in at(3,1,7,13,22)]==[263,8951909,1039987,8954115]
assert ops['OnScene00003'][4]==('LOADBOOL',5,1,0)
assert at(4,4,10)==at(7,9,15)==['PlayCutScene']*2
assert [t[key] for key in at(4,5,11)+at(7,10,16)]==[2642,2643,2644,2645]
assert at(5,9,17)==['ScreenImage','LogMessageContentOpen'] and [t[key] for key in at(5,10,18)]==[1005,20080]
assert at(8,36,42)==['QuestReward','QuestCompleted']
assert [ops['IsAcceptEvent'][i][3] for i in (5,20,23,26,29,31,34)]==['SEQ_2','SEQ_3','BASE_ID_TERRITORY_TYPE','OBJ_KIND_PC','GetCurrentTerritoryType','TERRITORYTYPE1','GetQuestBitFlag8']
assert [t[f'TERRITORYTYPE{i}']for i in range(2)]==[1028,959]
ops=load(69935)
assert at(0,3)==['QuestOffer'] and at(1,52,57,62,66)==['WalkOut','QuestAccepted','Transparency','WaitForTransparency']
print('69934 flight and 69935 issuer OK')
