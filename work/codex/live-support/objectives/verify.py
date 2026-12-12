"""Native evidence and isolated replay of host-confirmed successes. No live event dispatch."""
from hashlib import sha256
from pathlib import Path
import json,sys,importlib.util
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
ROOT=WORK.parents[1]
H=WORK/'expansion-handoff'
BASE="6f32a13"
sys.path.insert(0,str(H/'multi-talk-flags'))
import driver
if not __debug__:raise RuntimeError("Assertions required")
spec=importlib.util.spec_from_file_location('rc',H/'duty-receivers/verify.py')
rc=importlib.util.module_from_spec(spec)
spec.loader.exec_module(rc)
u=rc.u
c=rc.c
old=rc.old
read=u.read
ids=[65711,69391,66002,65843,66039,65938,69389]
Q=ROOT/Path("data/original-client/quests")
arch=c.branch.ARCHIVE
d={q["questId"]:q for q in read(Q/"definitions-e25d.json")["quests"] if q["questId"] in ids}

tc=u.native('Quest',set(ids))
meta=read(H/'objective-args/sources.json')
def reg(raw):
 fs={f.path:f for f in u.iter_protos(u.parse(raw))}
 out={}
 for f in fs.values():
  ops=u.instructions(f)
  for a,b in zip(ops,ops[1:]):
   if a[0]=='CLOSURE' and b[0]=='SETTABLE' and b[1]==0 and b[3]==a[1]:out[b[2]]=fs[f"{f.path}.{a[2]}"]
 return out

fs={q:reg((arch/meta[str(q)]['raw']).read_bytes())for q in ids}
ops={q:{k:u.instructions(v)for k,v in fs[q].items()}for q in ids}
tab={q:u.params(tc[q],"QuestParams",50,"ScriptArg")for q in ids}
import struct
spec=importlib.util.spec_from_file_location("intro",H/"contact-duty-intro/verify.py")
intro=importlib.util.module_from_spec(spec)
spec.loader.exec_module(intro)
local=intro.local
u32=local.u32
obj={r['eobjId']for a in d.values()for s in a['steps']for r in s.get('targetEobj',[])}


import gzip
with gzip.open(c.branch.ROUTES,"rt",encoding="utf8") as f:
 hints={x["quest_id"]:(line,x) for line,r in enumerate(f,1)if(x:=json.loads(r))["quest_id"]in ids}

def listener(q,s,k="Listener"):
 return tc[q][f"QuestListenerParams[{s}].{k}"]


def step(q,s=1):
 r,=[t for t in d[q]["steps"]if t["seq"]==s]
 return r


def op(q,fn,pc,key):
 item=ops[q][fn][pc]
 assert item[0] in ["GETTABLE","SELF"] and item[3]==key,(q,fn,pc,key,item)


checked={65711:["AL1","BH2","BL1"],69391:["AL1","BH3","AL1"],66002:["AL1","AL3","AL1","AL1","AL1"],
         65843:["AL3"],66039:["AH3"],65938:["AL1"],69389:["AL1"]}
records={}
for q in ids:
 m=meta[str(q)]
 assert sha256((arch/m["raw"]).read_bytes()).hexdigest()==m["sha256"]
 assert tc[q]["Id"]==d[q]["nativeId"] and hints[q][1]["quest_id"]==q
 lines=[]
 for pc,o in enumerate(ops[q]["IsTodoChecked"]):
  if o[0]!="SELF" or not str(o[3]).startswith("GetQuestUI8"):continue
  cmp=ops[q]["IsTodoChecked"][pc+3]
  assert cmp[:2]==("LE",1) and cmp[2]>=256 and cmp[3]==o[1]
  limit=int(fs[q]["IsTodoChecked"].consts[cmp[2]-256])
  lines.append(dict(pc=pc,field=o[3][8:],limit=limit))
 assert [v["field"][-2:]+str(v["limit"])for v in lines]==checked[q]
 assert tc[q]["TodoParams[0].ToDoQty"]==step(q)["todos"][0]["qty"]
 records[q]=dict(nativeId=d[q]["nativeId"],raw=m["raw"],sha256=m["sha256"],checked=lines,
                 sheetQty=tc[q]["TodoParams[0].ToDoQty"],gates=[],r10Line=hints[q][0],
                 r10Hints=[[r["sequence"],r["interaction"]]for r in hints[q][1]["steps"]if r["sequence"]in (1,2,3,4)])
for q in (65711,69391,65843,66039):
 assert ops[q]["IsAcceptEvent"]==ops[q]["IsAnnounce"]

# Source is the TC LVB layer-set inclusion and the named LGB. Level is optional, never filled from a layout id.
expected={2000141:2538891,2000147:2648853,2000148:2648854,2000149:2648855,2000010:1450121,
          2001279:3929264,2000451:4219429,2000449:4219537,2000268:3505674,
          2001368:3951891,2001369:3951893,2001735:4161181,2001740:4164999,
          2001255:3927161,2001256:3927155,2001257:3927157,2001258:3927159,2001259:3927160}
assert set(expected)==obj
owner={val:q for q in ids for sym,val in tab[q].items()if sym.startswith("EOBJECT")}
assert {k:r['Column9'] for k,r in u.native("EObj",obj).items()}==owner
expected.update({1002640+n:3929260+n for n in range(4)})
ranges={3929588:66002,8371791:69389}
level=u.native("Level",set(expected.values())|set(ranges),{'Object','Territory','Type','X','Y','Z'})
lays={}
sources={}
for z,row in c.terms.rows('TerritoryType',["Bg"],{134,140,141,148}).items():
 path="bg/"+row["Bg"]
 lvb,_=local.archives.read(path+".lvb")
 header=20+u32(lvb,32)
 first=header+u32(lvb,header)
 sets={u32(lvb,first+28*i+4):u32(lvb,first+28*i+16) for i in range(u32(lvb,header+4))}
 table=20+u32(lvb,40)
 key=path.rsplit("/",1)[0]+("/planner.lgb" if z==148 else "/planevent.lgb")
 assert key in [local.cstr(lvb,table+u32(lvb,table+4*i)) for i in range(u32(lvb,44))]
 data,_=local.archives.read(key)
 group,=local.parse(data,objects=True)["groups"]
 for layer in group["layers"]:
  for x in layer.get("objects",[]):
   i=x['id']
   at=x['at']
   tag=u32(data,at)
   base=u32(data,at+48) if tag in (45,8)else 0
   if base not in obj|set(range(1002640,1002644)) and i not in [3929588,8371791]:continue
   ref=layer['at']+u32(data,layer['at']+20)
   include=u32(data,ref+12)
   pos=struct.unpack_from('<3f',data,at+12)
   assert i not in lays and struct.unpack_from('<3I',data,ref)==(1,12,1)
   assert sets[include]==z
   if tag==49:
    q=ranges[i]
    assert tab[q]["EVENTRANGE0"]==i
   else:
    q=owner[base] if tag==45 else 66002
    assert expected[base]==i
   if i in level:
    r=level[i]
    assert (r["Type"],r["Territory"])==(tag,z)
    if tag!=49:assert r["Object"]==base
    assert max(abs(r[k]-p)for k,p in zip("XYZ",pos))<.002,(i,r,pos)
   sources[z]=dict(path=key,sha256=sha256(data).hexdigest(),lvbSha256=sha256(lvb).hexdigest())
   lays[i]=dict(quest=q,zone=z,layer=u32(data,layer['at']),include=include,offset=at,type=tag,
                base=base or None,level=i if i in level else None,position=[round(p,5)for p in pos])
assert set(lays)==set(expected.values())|set(ranges)
for z in sources:
 current={e['instanceId']:e['eobjBaseId']for e in read(Q.parent/f'npcs/{z}.json')['eobjs']}
 for i,l in lays.items():
  if l["zone"]==z and l["type"]==45:
   l["inExistingTable"]=current.get(i)==l["base"]
   assert l["inExistingTable"]==(z!=148)
assert 1450121 not in level and all(i in level for i in (2538891,2648853,2648854,2648855,3505674,3929264,4219537))
assert {i for i,l in lays.items()if l["type"]==45 and i not in level}=={1450121,4219429,3927155,3927157,3927159,3927160}


def gate(q,s,slot,sym,pc,bit,field=None,limit=None):
 target=tab[q][sym]
 assert listener(q,slot)==target
 for fn in ["IsAcceptEvent","IsAnnounce"]:
  seq=[o[3]for o in ops[q][fn][:pc] if o[0]=="GETTABLE" and str(o[3]).startswith("SEQ_")][-1]
  assert seq==f"SEQ_{s}"
  op(q,fn,pc,sym)
  a=ops[q][fn]
  if field:
   assert a[pc+3][0]=="LOADK" and a[pc+3][2]==limit
   op(q,fn,pc+4,"GetQuestUI8"+field)
   offset=12 if q==65711 else 11
   assert a[pc+offset-4][0]=="LE"
  else:offset=3
  op(q,fn,pc+offset,"GetQuestBitFlag8")
  assert a[pc+offset+2][0]=="LOADK" and a[pc+offset+2][2]==bit
  assert a[pc+offset+4][0]=="EQ" and a[pc+offset+4][3] is False
 records[q]["gates"].append(dict(sequence=s,slot=slot,base=target,instance=expected.get(target,target),
                                 pc=pc,flag=bit,field="UI8"+field if field else None,limit=limit))


for n,(f,m)in enumerate([("AL",1),("BH",2),("BH",2),("BL",1)]):
 gate(65711,1,n,"EOBJECT"+str(n),9+n*22,n+1,f,m)
gate(69391,1,0,"EOBJECT0",8,1,"AL",1)
assert tab[69391]["ITEM0"]==2003026 and tab[69391]["ENEMY0"]==142
op(69391,"IsAcceptEvent",29,"ENEMY0")
assert ops[69391]["IsAcceptEvent"][32][2]==3
for pc in (33,40):op(69391,"IsAcceptEvent",pc,"GetQuestUI8BH")
assert [listener(69391,1,k)for k in ("Listener","ConditionType","ConditionValue")]==[142,1,120]
gate(66002,1,1,"ACTOR1",8,1,"AL",1)
for n in range(3):gate(66002,2,3+n,"ACTOR"+str(n+2),37+21*n,n+1,"AL",3)
gate(66002,3,13,"ACTOR1",138,1,"AL",1)
gate(66002,4,15,"EOBJECT0",167,1,"AL",1)
for n in range(2):
 pc=106+6*n
 op(66002,"IsAcceptEvent",pc,"ENEMY"+str(n))
 assert ops[66002]["IsAcceptEvent"][pc+3][0:3:2]==("LOADBOOL",1)
gate(65843,1,1,"EOBJECT0",8,1)
assert listener(65843,1,"QuestUInt8A")==8 and tab[65843]["ITEM0"]==2000212
op(65843,"IsEventItemUsable",5,"SEQ_1")
op(65843,"IsEventItemUsable",8,"ITEM0")
assert ops[65843]["IsEventItemUsable"][11][0:3:2]==("LOADBOOL",1)
assert [a[0:3:2]for a in ops[65843]["GetTodoArgs"][13:15]]==[("LOADK",0)]*2
for n in range(3):gate(66039,1,2*n,"EOBJECT"+str(n),8+26*n,n+1)
op(66039,"GetTodoArgs",13,"GetQuestUI8AH")
assert ops[66039]["GetTodoArgs"][16][0:3:2]==("LOADK",3)
assert records[66039]["sheetQty"]==2 and records[65843]["sheetQty"]==0
assert [k["eventEnemy"]["levelRow"]for k in step(66039)["kills"]]==[3952090]*3
assert all(k["bnpcNameId"] is None for k in step(66039)["kills"])
for q,s,first in [(65938,1,3927183),(66002,2,3931777)]:
 assert [k["eventEnemy"]["levelRow"]for k in step(q,s)["kills"]]==[first,first]
# The only targetable object in this group is 2001255. No trigger command inferred.
assert tab[65938]["ITEM0"]==2000342 and listener(65938,0)==2001255
for q,pc,sym in [(65938,9,"EOBJECT0"),(69389,8,"EVENTRANGE0")]:
 op(q,"IsAcceptEvent",pc,sym)
 op(q,"IsAcceptEvent",pc+3,"GetQuestBitFlag8")
 assert ops[q]["IsAcceptEvent"][pc+5][0:3:2]==("LOADK",1)
 assert ops[q]["IsAcceptEvent"][pc+7][3]is False
for q,parts in [(65938,[(11,1),(17,2),(23,3),(29,4)]),(66002,[(10,0),(19,0),(25,1),(34,0),(43,2)])]:
 records[q]["targetDenied"]=[]
 for pc,key in parts:
  sym="EOBJECT"+str(key)
  op(q,"IsTargetingPossible",pc,sym)
  a=ops[q]["IsTargetingPossible"]
  assert a[pc+3][0:3:2]==("LOADBOOL",0) and a[pc+4][0]=="RETURN"
  seq=[o[3]for o in a[:pc]if o[0]=="GETTABLE"and str(o[3]).startswith("SEQ_")][-1]
  records[q]["targetDenied"].append([seq,tab[q][sym],pc+3])
op(69389,"GetConditionId",8,"EVENTRANGE0")
op(69389,"GetConditionId",11,"EVENT_STATE_MOUNT_LIGHT")
for fn,v in [("IsAcceptEvent",1),("IsAnnounce",0)]:
 op(69389,fn,34,"EOBJECT0")
 assert ops[69389][fn][37][0:3:2]==("LOADBOOL",v)
for q,k in [(66002,"OnScene00016"),(69389,"OnScene00002")]:
 assert {"IsBattleNpcTriggerOwner","IsBattleNpcOwner"}<={o[3]for o in ops[q][k]if o[0]=="SELF"}

# Candidate identities come from the scene's own text keys. This never selects a scene for dispatch.
residents={r[0]:r[1]for r in read(arch/'tables/ENpcResident.json')['rows']if 1002640<=r[0]<=1002643}
scenes={t['scene']:v['actor']['id'] for v in read(Q/'scenes/66002.json')['interactions']for t in v["scenes"]}
assert [scenes[k]for k in [8,11,14]]==[1002642,1002643,1002640]
records[66002]["sceneCandidates"]=[]
for sc,pc,key,npc in [(1,11,"SEVRIN",0),(2,17,"SEVRIN",0),(8,17,"AYLMER",1),(11,17,"EYRIMHUS",2),
                       (14,17,"SOZAIRARZAI",3),(18,12,"SEVRIN",0),(24,12,"SEVRIN",0)]:
 text=ops[66002][f"OnScene{sc:05}"][pc][3]
 assert "_"+key+"_"in text
 actor=1002640+npc
 records[66002]["sceneCandidates"].append(dict(scene=sc,pc=pc,key=text,existing=scenes[sc],inferred=actor,name=residents[actor]))
assert all(ops[66002][f"OnScene{n:05}"]==[("RETURN",0,1,0)]for n in (31,32))

# Enemy name is TC text. Relation from points to names remains a legacy candidate, separate from the TC Level object.
specs=[(65843,141,187,575,[2,3,4],[3785130,3785131,3785134]),
       (66039,140,187,901,[1,3,5],[3952090,3952281,3952286]),
       (66002,134,52,283,[8,9],[3931777,3931779]),(65938,134,39,962,[1,2],[3927183,3927184]),
       (69389,141,355,328,[1],[4142933])]
names={n:x["Column0"] for n,x in u.native("BNpcName",{120,575,901,283,962,328}).items()}
points=u.native('Level',{i for *_,ii in specs for i in ii},{'Object','Territory','Type'})
spawn={z:read(Q.parent/f'spawns/{z}.json')for z in sources}
legacy={r["questId"]:[p["levelRow"]for p in r["placements"]]for r in read(Q/'spawn-groups-e25d.json')["groups"]if r["questId"]in ids}
assert legacy=={65843:[3785130,3785131,3785134],65938:[3927183,3927183],66002:[3931777,3931777],69389:[4142933]}
for q,z,base,name,slots,ii in specs:
 records[q]["existingSpawnGroup"]=legacy.get(q)
 records[q]["enemies"]=[]
 for j,(slot,i)in enumerate(zip(slots,ii,strict=True)):
  assert tab[q]["ENEMY"+str(j)]==i
  assert [listener(q,slot,k)for k in ("Listener","ConditionType","ConditionValue")]==[base,3,i]
  assert [points[i][k]for k in ("Object","Territory","Type")]==[base,z,9]
  g,=[r for r in spawn[z]["separate"]["legacyQuest"]if any(p["instanceId"]==i for p in r["points"])]
  assert (g["bnpcBase"]["value"],g["bnpcName"]["id"]["value"])==(base,name)
  assert names[name]==g["bnpcName"]["tcName"]["value"]
  row=dict(slot=slot,level=i,zone=z,base=base,nameIdCandidate=name,tcName=names[name],legacyGroup=g["groupKey"])
  if q in (65843,66039,69389):
   pc=21+j*(26 if q==66039 else 13)
   field=["AL","BH","BL"][j]if q==66039 else "AL"
   limit=3 if q==65843 else 1
   op(q,"IsAcceptEvent",pc,"ENEMY"+str(j))
   op(q,"IsAcceptEvent",pc+4,"GetQuestUI8"+field)
   assert ops[q]["IsAcceptEvent"][pc+3][0:3:2]==("LOADK",limit)
   assert ops[q]["IsAcceptEvent"][pc+7][0]=="LT"
   row.update(pc=pc,field="UI8"+field,limit=limit)
  records[q]["enemies"].append(row)

group,=[g for g in spawn[148]["ambient"]if g["groupKey"]=="148.ambient.120.142"]
assert group["bnpcBase"]["value"]==142 and group["bnpcName"]["id"]["value"]==120
assert group["bnpcName"]["tcName"]["value"]==names[120]
ambient=sorted({p["instanceId"]for p in group["points"]})
assert len(ambient)==19 and {1133042,1133044,1133047}<=set(ambient)
records[69391]["ambient"]=dict(group=group["groupKey"],points=ambient,name=names[120],slot=1)
if __name__=="__main__":
 patch=driver.patch(HERE,"objectives.patch","StationObjectives.cs.in",[" or ".join(map(str,ambient))])
 result=driver.replay(HERE,BASE,[patch],lambda tree:None)
 assert result["routes"]==61 and result["denied"]>200 and not result["live"]
 record=dict(base=BASE,enabled=False,registered=False,live=False,synthetic=True,patch=patch.name,
             scripts=records,lgb=sources,placements=lays,replay=result,
             open=["host-dispatch","spawn-trigger","scene-outcome","66039-count","A12-order","legacy-name-map"])
 (HERE/"verified.json").write_text(json.dumps(record,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
 print(len(records),len(lays),len(points),len(ambient),result)
