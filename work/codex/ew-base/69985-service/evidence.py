"""Read TC tables and decode local instructions without running quest scripts."""
from pathlib import Path
import runpy,hashlib,json
here=Path(__file__).resolve().parent
work=here.parents[1]
m=runpy.run_path(str(work/'ew-base/70000-follow/verify.py'))
src=m['src']
refs=m['read'](m['HAND']/'objective-args/sources.json')
import runpy
z=runpy.run_path(str(work/"ew-base/object-branches/verify.py"))
b=z['b'];u=b.module(z['HAND']/'short-main').u
reader=b.module(z['WORK']/'sb-base/68005-intro')
ref=z["read"](z["HAND"]/"objective-args/sources.json")["69985"]
raw=(reader.ARCH/ref['raw']).read_bytes()
assert reader.sha256(raw).hexdigest()==ref['sha256']
defs={x[2]:x[3]for f in u.iter_protos(u.parse(raw)) if f.path=="0.2" for x in u.instructions(f) if x[0]=="SETTABLE" and str(x[2]).startswith("PLANDEF_")}
ops=m['registered'](raw)
rows=src.native("Quest",{69985,69986})
q=rows[69985]
assert [(r['PreviousQuest[0]'],r['IssuerStart'],r['IssuerLocation'],r['ClassJobLevel[0]']) for r in [q,rows[69986]]]==[(69984,1040478,8957106,89),(69985,1040276,8929024,89)]
assert [q[f'QuestListenerParams[{i}].Listener'] for i in (8,17,27,31,41,42,52)]==[1040487,5010000,5020000,5010000,5020000,1040503,1038588]
assert [q[f'TodoParams[{i}].ToDoLocation[0]'] for i in range(7)]==[8957141,8957176,8957166,9036679,8957152,8957153,8929174]
t=src.params(q,'QuestParams',50,'ScriptArg')
def at(scene,*indices):
    return [ops[f'OnScene{scene:05}'][i][3] for i in indices]
def linked(scene,method):
    a=ops[f'OnScene{scene:05}']
    return [defs[a[i+1][3]] for i,x in enumerate(a) if x[3]==method]
assert at(0,3)==['QuestOffer'] and at(1,102)==['QuestAccepted']
assert linked(1,'BindCharacter')==list(range(8957107,8957115))
cast=[1036118,1036118,1036119,1026569,1026571,1026570,1032779,1036120,1015833]
assert linked(10,'CreateCharacter')==cast and linked(43,'CreateCharacter')==cast+[1036857]
for pc,name,key,value in [(1573,'ScreenImage','LOC_SCREENIMAGE0',1000),(1584,'LogMessageContentOpen','INSTANCEDUNGEON0',81)]:
    assert ops['OnScene00010'][pc:pc+5]==[('LOADK',15,name,0),('SELF',13,0,15),('LOADK',15,key,0),('GETTABLE',15,0,15),('CALL',13,3,1)]
    assert t[key]==value
assert at(29,9,17)==['ScreenImage','LogMessageContentOpen'] and [t[key]for key in at(29,10,18)]==[1007,20077]
assert [linked(i,'PlayCutScene')for i in (28,42,54)]==[[2701,2702],[2703],[2704]]
assert at(53,39,44,49,55)==['YesNo','CancelEventScene','QuestReward','QuestCompleted']
assert [ops['IsAcceptEvent'][i][3]for i in (212,221,223,226,332,341,343,346,359,366,373)]==['SEQ_3','GetCurrentTerritoryType','TERRITORYTYPE0','GetQuestBitFlag8','SEQ_5','GetCurrentTerritoryType','TERRITORYTYPE1','GetQuestBitFlag8','SEQ_6','GetQuestUI8AL','GetQuestBitFlag8']
assert [t[f'TERRITORYTYPE{i}'] for i in (0,1)]==[1030,956]
expected={8957106:(8,1040478,956),8957141:(8,1040487,956),8957176:(51,0,978),8957166:(51,0,1030),9036679:(51,0,995),8957152:(51,0,956),8957153:(8,1040503,956),8929174:(8,1038588,962),8929024:(8,1040276,962),8957150:(45,2012229,956),8994535:(45,2012230,1030)}
expected.update({8957107+i:(8,1040479+i,956) for i in range(8)})
fields=('Type','Object','Territory')
actual=src.native('Level',set(expected),set(fields))
assert {i:tuple(row[k] for k in fields) for i,row in actual.items()}==expected
gap=runpy.run_path(str(work/'ew-base/69985-gap/verify.py'))
ids={k for _,_,obs in gap['PLACES'].values() for k in obs}
levels=src.native('Level',ids,{'Type','Object','Territory','X','Y','Z'})
assert set(levels)==ids-{9062515}
files,places=gap['layouts'](levels)
layout=json.loads((work/'ew-base/69985-layout/verified.json').read_bytes())['layout']
assert layout['sha256']==files[956]['lgbSha256']
assert places[9062515]['object']==layout['eObj']==2012742
assert list(places[9062515]['position'])==[layout[k] for k in 'xyz']
dawn=src.native('DawnContent',{16,17})
assert [[dawn[k][f'Column{i}']for i in (0,8,9,10,11)]for k in (16,17)]==[[786,69985,2,2012229,2012742],[790,69985,4,2012230,0]]
roles=runpy.run_path(str(work/'expansion-handoff/duty-objective-roles/collect_roles.py'))['collect']()
a,b=[next(x for x in roles['rows'] if x['cfc']==i) for i in (786,790)]
assert a['binding']==[69985,2,81,978] and a['candidate']==[10293,13422] and a['todo']==31
assert [(x['sub'],x['text'])for x in a['objectives']]==[(i,30100+i)for i in range(6)]
assert b['binding']==[69985,4,20077,995] and not b['objectives'] and not b['candidate']
print('69985 static paths and 69986 issuer OK')
