from pathlib import Path
import sys,json
WORK=Path("work/codex").resolve()
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
short=b.module(HAND/"short-main")
sys.path.insert(0,str(WORK/'systems/solo-round2'))
import native
lv=native.rows('Level',['Object','Territory','Type'])
from compare import match,battle
from copy import deepcopy
from hashlib import sha256
if not __debug__:raise RuntimeError()
here=Path(__file__).resolve().parent
index=[]
proof=[]
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([67176,69190,70415,70000]):
 d=json.loads(Path(f"data/story/scenes/{n}.json").read_bytes())
 assert d["questId"]==n and not k["enabled"]
 scenes={s["scene"]:s for s in d["scenes"]}
 assert set(scenes)=={int(x[7:]) for x in ops if x.startswith("OnScene")}
 for num,s in scenes.items():
  code=ops[s["handler"]]
  keys=[x[3]for x in code if type(x[3])==str and x[3].startswith("TEXT_")]
  cuts=[tab[x[3]]for x in code if type(x[3])==str and x[3].startswith("CUTSCENE") and x[3] in tab]
  texts=[x["text"]for x in s["steps"]if x.get("text")]
  index.append(dict(quest=n,scene=num,keys=keys,cuts=cuts,text=texts))
 p=dict(id=n,source=digest,live=False)
 if n==67176:
  a,b=[ops[f"OnScene{i:05d}"] for i in (21,24)]
  assert len(a)==len(b)==16 and [i for i in range(16)if a[i]!=b[i]]==[12]
  lines=[r["text"] for r in index if r["quest"]==n and r["scene"] in (21,24)]
  assert lines[0]==lines[1] and len(lines[0])==1
  p["sameText"]=match(index,n,"text",lines[0])
  assert p["sameText"]==[21,24]
  p["textHash"]=sha256(lines[0][0].encode()).hexdigest()
  p["keys"]={r[12][3]:match(index,n,"keys",[r[12][3]])for r in (a,b)}
  assert list(p["keys"].values())==[[21],[24]]
 elif n==69190:
  assert [ops["OnScene00037"][i][3] for i in (5,14)]==["CUTSCENE5","CUTSCENE6"]
  p["cuts"]=[tab["CUTSCENE5"],tab["CUTSCENE6"]]
  assert p["cuts"]==[2069,2070] and match(index,n,"cuts",p["cuts"])==[37]
  assert not match(index,n,"cuts",p["cuts"][::-1])
 elif n==70415:
  p["keys"]=[ops["OnScene00022"][i][3]for i in (12,18,30)]
  assert match(index,n,"keys",p["keys"])==[22]
  assert not match(index,n,"keys",p["keys"][::-1])
 else:
  assert tab["QUESTBATTLE0"]==5047 and ops["OnScene00016"][15][3]=="QUESTBATTLE0"
  r=ops["IsAcceptDirectorResult"]
  assert [r[i][3]for i in (50,55,58)]==["SEQ_5","DIRECTOR_RESULT_ID_INSTANCE_CONTENT","QUESTBATTLE0"]
  assert r[53]==("VARARG",8,2,0) and r[61]==("LOADBOOL",10,1,0)
  assert native.rows("ContentFinderCondition",["TerritoryType","Content"],{798})[798]==dict(TerritoryType=1013,Content=5047)
  assert lv[8961301]==dict(Object=1041179,Territory=1026,Type=8) and lv[8961365]["Territory"]==351
  for slot,seq,obj in [(15,5,1041179),(17,6,5020000)]:
   assert t[f"QuestListenerParams[{slot}].ActorSpawnSeq"]==seq and t[f"QuestListenerParams[{slot}].Listener"]==obj
  p["resultReads"]=[50,53,55,58,61]
 proof.append(p)
events=[
 dict(event="offer",stage=5,scene=16,zone=1026,actor=1041179,accepted=True),
 dict(event="enter",stage=5,cfc=798,zone=1013,content=5047),
 dict(event="result",stage=5,family="DIRECTOR_RESULT_ID_INSTANCE_CONTENT",arg1=5047,won=True),
 dict(event="return",stage=6,zone=351,slot=17)]
for row in events:row.update(session="synthetic",character="anon",attempt="a1",instance="b1",quest=70000)
assert not battle(events) and battle(events,True)
bad=0
for i,row in enumerate(events):
 for key,v in row.items():
  for drop in (True,False):
   alt=deepcopy(events)
   if drop:del alt[i][key]
   else:alt[i][key]=False if type(v)==bool else "different" if type(v)==str else v+1
   assert not battle(alt,True)
   bad+=1
for i in range(4):
 assert not battle(events[:i]+events[i+1:],True)
 bad+=1
result=dict(enabled=False,live=False,scenes=len(index),proof=proof,synthetic=events,rejected=bad)
(here/"verified.json").write_bytes((json.dumps(result,indent=2,ensure_ascii=False)+"\n").encode())
print(len(index),bad)
