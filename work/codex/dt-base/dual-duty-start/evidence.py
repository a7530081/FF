from pathlib import Path
import runpy,json
m=runpy.run_path(str(Path(__file__).resolve().parents[2]/'ew-base/70000-follow/verify.py'))
src=m['src'];c=m['c']
for id in (70495,70840):
 q=src.native("Quest",{id})[id]
 t=src.params(q,'QuestParams',50,'ScriptArg')
 ops=m['registered']((c.branch.ARCHIVE/m['read'](m['HAND']/'objective-args/sources.json')[str(id)]['raw']).read_bytes())
 a=id==70495
 assert q['PreviousQuest[0]']==id-1 and q['ClassJobLevel[0]']==100
 assert q['IssuerStart']==t['ACTOR0']==(1048011 if a else 1048161)
 assert q['IssuerLocation']==(10406938 if a else 10414091)
 assert [q[f'TodoParams[{i}].ToDoLocation[0]'] for i in range(3)]==([10406987,10407038,10407017] if a else [11555152,11556865,11556880])
 for key in ['IsAcceptEvent','IsAnnounce']:
  for j in (8,50 if a else 62):
   b=ops[key]
   assert b[j][-1]==('ACTOR0' if j==8 else 'ACTOR4' if a else 'ACTOR6')
   assert b[j+4][-1]=='GetQuestUI8AL' and b[j+7][0]=='LE' and b[j+11][-1]=='GetQuestBitFlag8' and b[j+15][-1] is False
 def calls(scene,method):
  code=ops[f'OnScene{scene:05}']
  return [t.get(code[j+1][-1]) for j,x in enumerate(code) if x[0]=='SELF' and x[-1]==method]
 talk,back=(5,13) if a else (7,21)
 assert len(calls(0,'QuestOffer'))==len(calls(1,'QuestAccepted'))==1
 assert calls(back,'PlayCutScene')==([3517,3402] if a else [3580,3581])
 assert calls(talk,'CreateCharacter')==([] if a else [1047302])
 if a:
  assert calls(5,'Menu')==[None] and ops['OnScene00005'][707]==('CALL',6,5,2)
 else: assert not calls(7,'Menu')
 ids=calls(1,'BindCharacter')+[q['TodoParams[0].ToDoLocation[0]']]+calls(talk,'BindCharacter')
 assert ids==([10406937,10406939,10406940,10406987,10406988,10406989,10406990] if a else
              [11547251,11547254,11547256,11547257,11547259,11555152,11555154,11555155,11555162,11555166,11555170])
 levels=src.native('Level',set(ids+[q['IssuerLocation']]),{'Object','Territory','Type'})
 for i,lid in enumerate([q['IssuerLocation']]+ids):
  r=levels[lid]
  assert r['Type']==8 and r['Territory']==(1192 if a else 1207 if i<6 else 1186)
  assert r['Object']==t[f'ACTOR{i}']
  if i: assert r['Object']==q[f'QuestListenerParams[{i-1}].Listener']
 print(id,ids,calls(back,'PlayCutScene'))
here=Path(__file__).resolve().parent
prior=here.parent/'dual-duty-boundary'
raw=runpy.run_path(str(prior/'verify.py'))['extract']()
assert json.loads(json.dumps(raw))==json.loads((prior/'verified.json').read_bytes())
