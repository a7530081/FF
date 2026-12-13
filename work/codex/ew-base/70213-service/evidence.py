"""Read TC tables and decode local instructions without running quest scripts."""
from pathlib import Path
import runpy,hashlib,json
here=Path(__file__).resolve().parent
work=here.parents[1]
m=runpy.run_path(str(work/'ew-base/70000-follow/verify.py'))
src=m['src']
refs=m['read'](m['HAND']/'objective-args/sources.json')
ids=[70212,70213,70214,70271]
rows=src.native('Quest',set(ids))
assert [(rows[i]['PreviousQuest[0]'],rows[i]['IssuerStart'],rows[i]['ClassJobLevel[0]'],rows[i]['GilReward']) for i in ids]==[
    (70211,1044289,90,1217),(70212,1037646,90,4235),(70213,1044291,90,1274),(70214,1039645,90,1346)]
q=rows[70213]
assert q['IssuerLocation']==8866625 and q['TargetEnd']==1044291 and rows[70214]['IssuerLocation']==9553602
assert [q[f'QuestListenerParams[{i}].Listener'] for i in (0,2,5,9,13,14)]==[1041091,1037697,5020000,5010000,5020000,1044291]
assert [q[f'TodoParams[{i}].ToDoLocation[0]'] for i in range(6)]==[8994064,8866699,9620424,9618774,9618794,9553602]
assert [(q[f'OptionalItemReward[{i}]'],q[f'OptionalItemCountReward[{i}]'],q[f'OptionalItemIsHQReward[{i}]'])for i in range(3)]==[(33918+i,1,False)for i in range(3)]
expected={8866625:(8,1037646,957),8994064:(8,1041091,957),8866699:(8,1037697,957),9620424:(51,0,1125),
          9618770:(45,2013240,1125),9618774:(51,0,1095),9618794:(51,0,957),9553602:(8,1044291,957),
          9228722:(8,1039649,963),9160828:(8,1039645,963)}
fields=('Type','Object','Territory')
actual=src.native('Level',set(expected),set(fields))
assert {i:tuple(row[k] for k in fields) for i,row in actual.items()}==expected
def load(i):
    ref=refs[str(i)]
    blob=(m['c'].branch.ARCHIVE/ref['raw']).read_bytes()
    assert hashlib.sha256(blob).hexdigest()==ref['sha256']
    return m['registered'](blob),src.params(rows[i],'QuestParams',50,'ScriptArg')
ops,t=load(70213)
def at(scene,*indices):
    return [ops[f'OnScene{scene:05}'][i][3] for i in indices]
def movies(i):
    a=ops[f'OnScene{i:05}']
    return [t[a[j+1][3]] for j,x in enumerate(a) if x[3]=='PlayCutScene']
assert at(0,3)==['QuestOffer'] and at(1,127)==['QuestAccepted']
assert at(4,33,38)==['YesNo','CancelEventScene']
assert movies(7)==[2982] and movies(15)==[2983,2984,2985]
assert at(8,9,17)==['ScreenImage','LogMessageContentOpen'] and [t[x]for x in at(8,10,18)]==[1156,20086]
assert at(16,48,54)==['QuestReward','QuestCompleted']
a=ops['IsAcceptEvent']
for i in (0,30):
    assert [a[i+j][3] for j in [12,19]]==['GetQuestUI8AL','GetQuestBitFlag8']
    assert a[i+11][2]==a[i+21][2]==1
for i in (0,72):
    assert [a[i+j][3] for j in [74,77,80,85]]==['BASE_ID_TERRITORY_TYPE','OBJ_KIND_PC','GetCurrentTerritoryType','GetQuestBitFlag8']
    assert a[i+87][2]==1
assert [t[a[i][3]]for i in (82,154)]==[1125,957]
ops,t=load(70214)
assert at(1,65)==['QuestAccepted'] and at(2,24)==['YesNo']
assert movies(3)==[2986] and movies(6)==[3048,2987]
assert at(5,59,65)==['QuestReward','QuestCompleted']
roles=runpy.run_path(str(work/'expansion-handoff/duty-objective-roles/collect_roles.py'))['collect']()
r,=[x for x in roles['rows'] if x['cfc']==886]
assert r['binding']==[70213,4,20086,1095] and not r['objectives'] and not r['candidate']
print('70212 → 70213 → 70214 → 70271 TC evidence OK')
