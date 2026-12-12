from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="d745baef"
if not __debug__:raise RuntimeError()
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import driver
short=b.module(HAND/"short-main")
sys.path.insert(0,str(WORK/'systems/solo-round2'))
import native
lv=native.rows('Level',['Object','Territory','Type'])
w=WORK
h=HAND
proof=[]
rows=[]
ids=[67645,67232,67646,67589,67659,67548]
qs={q["questId"]:q for q in json.loads("\n".join(l[1:]for l in (h/"job-quests/job-quests.patch").read_text(encoding="utf8").splitlines()[5:] if l.startswith("+")))["quests"]}
cat=json.loads((HAND/"job-stage-catalog/catalog.json").read_bytes())
todo=[r for r in cat if r['type']=='unresolved' and not r['capabilities']]
pairs=[(r['quest'],next(s for s in qs[r["quest"]]["steps"]if s["seq"]==r["sequence"]))for r in todo]
gaps=[]
tc=short.u.native("Quest",set(qs))
seen=[]
for n,s in pairs:
 if (n,s['seq']) not in [(67553,1),(70393,4),(67238,2),(68120,4)]:continue
 k=qs[n];t=tc[n]
 src=json.loads(Path(f"data/story/scenes/{n}.json").read_bytes())["source"]
 path=(short.m.ARCH/src["raw"]).resolve()
 assert (short.m.ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
 raw=path.read_bytes()
 ops={a:short.u.instructions(f) for a,f in short.m.registered(raw).items()}
 tab=short.u.params(t,"QuestParams",50,"ScriptArg")


 seq=s["seq"]
 obj=(s["targetEnpc"]or s["targetEobj"])[0]
 target=obj.get("enpcBaseId",obj.get("eobjId"))

 assert not k["enabled"]
 get=ops["GetEventItems"];trade=ops["getNpcTradeItemInfo"]
 if n==70393:
  assert trade[19][3]=="SEQ_4" and trade[22][0]=="JMP" and trade[23][3]=="SEQ_FINISH"
  assert ops["OnScene00041"][0][3]=="GetNumOfItems" and ops["OnScene00041"][1][3]=="ITEM2"
  assert get[58][3]==get[74][3]=="ITEM3" and get[63][3]==get[79][3]=="ITEM2"
  assert trade[30][3]=="ITEM3"
  gaps.append([n,seq,"count-not-trade",tab["ITEM2"],tab["ITEM3"]]);continue
 scene,key={67238:(11,"ITEM0"),67553:(4,"ITEM0"),68120:(21,"ITEM3")}[n]
 pcs=[]
 for st in [seq,seq+1]:
  pc=next(i for i,x in enumerate(get)if x[3]==f"SEQ_{st}")
  assert get[pc+4][3]==key and get[pc+5][3]=="GetQuestUI8BH"
  pcs.append(pc+4)
 at=next(i for i,x in enumerate(trade)if x[3]==f"SEQ_{seq+1}")
 assert trade[at+7][3]==key and trade[at+8][2]==1
 npc=tab[trade[at+3][3]]
 r=ops[f"OnScene{scene:05d}"]
 call,=[i for i,x in enumerate(r) if x[3]=="NpcTrade"]
 assert r[call+1][3]=="NPC_TRADE_INVENTORY_MODE_EVENT" and r[call+5][0]=="EQ" and r[call+5][3]==1
 def point(st,obj):
  i,=[i for i in range(64)if t[f"QuestListenerParams[{i}].Listener"]==obj and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==st]
  place,=[i for i,v in lv.items()if v["Object"]==obj and v["Type"]==(8 if obj<2000000 else 45)]
  return [i,obj,lv[place]["Territory"],place]
 enemy=tab.get("ENEMY0",0) if n==68120 else 0
 if enemy:
  assert lv[enemy]==dict(Object=7822,Territory=620,Type=9)
  for f in ["IsAcceptEvent","IsAnnounce"]:
   code=ops[f];start=next(i for i,x in enumerate(code)if x[3]=="SEQ_4")
   assert code[start+16][3]=="ENEMY0" and code[start+19][2]==1
 row=[n,seq,tab[key],*point(seq,target),*point(seq+1,npc),scene,enemy,lv[enemy]["Object"]if enemy else 0]
 rows.append("            "+str(n)+"=>new("+",".join(map(str,row[1:]))+"),")
 proof.append(dict(identity=row,pc=pcs,trade=at+7,call=call,hash=short.m.sha256(raw).hexdigest(),next=min(i["seq"]for i in k["steps"]if i["seq"]>seq+1)))
assert len(proof)==3 and len(gaps)==1
def setup(tree):
    shutil.copyfile(HAND/"duty-finish/Fixture.cs.in",tree/"src/Reimagined.Runs/AtLastDuty.cs")
    (tree/"cases.json").write_bytes(json.dumps(proof).encode())
src=(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("{{ROWS}}","\n".join(rows)).rstrip().splitlines()
path=HERE/"pairs.patch"
name="src/Reimagined.Runs/JobItemPairs.cs"
path.write_text("\n".join([f"diff --git a/{name} b/{name}","new file mode 100644","--- /dev/null","+++ b/"+name,
                 f"@@ -0,0 +1,{len(src)} @@",*["+"+line for line in src]])+"\n",encoding="utf8",newline="\n")
import difflib,subprocess
def append(file,old,anchor,insert):
 assert old.count(anchor)==1
 new=old.replace(anchor,anchor+insert)
 with path.open("a",encoding="utf8",newline="\n") as f:
  f.write(f"diff --git a/{file} b/{file}\n")
  f.writelines(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+file,"b/"+file,n=1))
client="src/Reimagined.Runs/ClientQuests.cs"
old=subprocess.check_output(["git","show",BASE+":"+client],cwd=WORK).decode().replace("\r\n","\n")
append(client,old,"    public int Seq { get; set; }\n    public int Flags { get; set; }\n","    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]\n    public RunService.JobPickup? PendingJobPickup { get; set; }\n")
stack=[HAND/"job-quests/job-quests.patch",HAND/"job-interviews/contacts.patch",HAND/"job-single-contact/single.patch",HAND/"job-search-contact/search.patch",HAND/"job-event-groups/groups.patch",HAND/"job-object-events/objects.patch",HAND/"job-object-sets/sets.patch",HAND/"job-range-events/range.patch",HAND/"job-battle-return/return.patch",HAND/"job-mixed-contact/mixed.patch",HAND/"job-rescue/rescue.patch",path]
result=driver.replay(HERE,BASE,stack,setup,["data/jobs",driver.BOOK/"quest-exp.json"])
assert result["stages"]==3
(HERE/"verified.json").write_bytes((json.dumps(dict(gaps=gaps,base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
