"""Read TC tables and decode local instructions without running quest scripts."""
from pathlib import Path
import runpy,hashlib,json
here=Path(__file__).resolve().parent
work=here.parents[1]
m=runpy.run_path(str(work/'ew-base/70000-follow/verify.py'))
src=m['src']
refs=m['read'](m['HAND']/'objective-args/sources.json')
c=m['c']
q=src.native("Quest",{70000})[70000]
t=src.params(q,'QuestParams',50,'ScriptArg')
ops=m['registered']((c.branch.ARCHIVE/m['read'](m['HAND']/'objective-args/sources.json')['70000']['raw']).read_bytes())
assert (q['PreviousQuest[0]'],q['ClassJobLevel[0]'],q['IssuerStart'],q['IssuerLocation'])==(69999,90,1042216,9064134)
assert [q[f'TodoParams[{i}].ToDoLocation[0]'] for i in range(5)]==[8959867,8962536,8961300,8962247,8961301]
assert [q[f'QuestListenerParams[{i}].Listener'] for i in (1,9,11,13,15)]==[5010000,5020000,5010000,5020000,1041179]
levels={9064134:(1042216,960,8),8961296:(2012370,960,45),8962534:(2012371,1029,45),8961301:(1041179,1026,8),
        8959867:(0,973,51),8962536:(0,1029,51),8961300:(0,997,51),8962247:(0,1026,51)}
assert {i:(r['Object'],r['Territory'],r['Type']) for i,r in src.native('Level',set(levels),{'Object','Territory','Type'}).items()}==levels
for i,j,n,v in [(0,3,'QuestOffer',None),(1,781,'Menu',None),(1,996,'QuestAccepted',None),
    (1,1011,'ScreenImage',1001),(1,1019,'LogMessageContentOpen',84),(10,2,'PlayCutScene',2724),
    (11,9,'ScreenImage',1004),(11,17,'LogMessageContentOpen',20079),(14,2,'PlayCutScene',2725),(16,14,'YesNoQuestBattle',5047)]:
    a=ops[f'OnScene{i:05}']
    assert a[j][0]=='SELF' and a[j][-1]==n
    if v: assert t[a[j+1][-1]]==v
assert [x[-1].split('_')[-1] for x in ops['OnScene00001'][783:786]]==['019','020','021']
roles=runpy.run_path(str(work/'expansion-handoff/duty-objective-roles/collect_roles.py'))['collect']()
pair={r['cfc']:r for r in roles['rows'] if r['cfc'] in (792,796)}
assert pair[792]['binding']==[70000,1,84,973] and pair[796]['binding']==[70000,3,20079,997]
assert [o['text'] for o in pair[792]['objectives']]==list(range(30800,30806))
assert pair[796]['mode']=='noTodo' and all(not r['candidate'] for r in pair.values())
print([(i,r['mode'],r['todo']) for i,r in pair.items()])
