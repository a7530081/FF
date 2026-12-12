from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="e20609ee"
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
 if (n,s['seq']) not in [(67598,3),(67560,5)]:continue
 k=qs[n];t=tc[n]
 src=json.loads(Path(f"data/story/scenes/{n}.json").read_bytes())["source"]
 path=(short.m.ARCH/src["raw"]).resolve()
 assert (short.m.ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
 raw=path.read_bytes()
 ops={a:short.u.instructions(f) for a,f in short.m.registered(raw).items()}
 tab=short.u.params(t,"QuestParams",50,"ScriptArg")


 seq=s["seq"]
 slots=[i for i in range(64) if t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==seq]

 def fld(i,key):return t[f"QuestListenerParams[{i}].{key}"]
 assert not k["enabled"] and s["todos"][0]["qty"]==3
 first=slots[0]
 area=tab["EVENTRANGE0"]
 obj=tab["EOBJECT0"]
 place,=[i for i,v in lv.items() if v["Type"]==45 and v["Object"]==obj]
 zone=lv[place]["Territory"]
 assert fld(first,"Listener")==5000000 and fld(first,"ConditionValue")==area
 assert lv[area]==dict(Object=5000000,Territory=zone,Type=49) and fld(first+1,"Listener")==obj
 marker=t[f"TodoParams[{seq-1}].ToDoLocation[0]"]
 assert lv[marker]==dict(Object=0,Territory=zone,Type=51)
 enemies=[]
 for i in range(3):
  pos=tab[f"ENEMY{i}"]
  assert fld(first+2+i,"ConditionValue")==pos
  base=fld(first+2+i,"Listener")
  assert lv[pos]==dict(Object=base,Territory=zone,Type=9)
  enemies.append([pos,base])
 for f in ("IsAcceptEvent","IsAnnounce"):
  r=ops[f]
  i,=[i for i,x in enumerate(r) if x[3]==f"SEQ_{seq}"]
  assert r[i+16][3]=="EOBJECT0" and r[i+19][3]=="GetQuestBitFlag8" and r[i+21][2]==1
  for j,label in enumerate(("EVENTRANGE0","ENEMY0","ENEMY1","ENEMY2")):
   p=i+(3 if j==0 else 29+13*(j-1))
   assert r[p][3]==label and r[p+3][2]==3 and r[p+4][3]=="GetQuestUI8AL"
 v=ops["IsTodoChecked"];pc=10+(seq-1)*11
 assert v[pc+2][3]=="GetQuestBitFlag8" and v[pc+4][2]==1 and v[pc+5][0]=="TAILCALL"
 if n==67598:
  assert tab["ITEM0"]==2001875
  for i,j,slot,npc,level in [(19,4,21,1011935,5810995),(45,5,24,1015046,5931060)]:
   r=ops["getNpcTradeItemInfo"]
   assert r[i][3]==f"SEQ_{j}" and tab[r[i+3][3]]==npc==fld(slot,"Listener")
   assert fld(slot,"ActorSpawnSeq")==j and lv[level]==dict(Type=8,Territory=398,Object=npc)
   assert r[i+7][3]=="ITEM0" and r[i+8][2]==1
  assert all(ops["GetEventItems"][i][3]=="GetQuestUI8BH" for i in [25,36,47])
  assert all(any(x[3]=="NpcTrade"for x in ops[f"OnScene000{z}"])for z in (25,29))
 else:assert t["TodoParams[4].ToDoLocation[1]"]==5940556 and tab["ACTOR5"]==1015185
 identity=[n,seq,first,area,first+1,obj,zone,place,marker,tab.get("ITEM0",0)]
 rows.append("            ("+",".join(map(str,identity))+")=>["+",".join(f"({p},{base})"for p,base in enemies)+"],")
 proof.append(dict(identity=identity,enemies=enemies,hash=short.m.sha256(raw).hexdigest()))
assert len(proof)==2
def setup(tree):
    shutil.copyfile(HAND/"duty-finish/Fixture.cs.in",tree/"src/Reimagined.Runs/AtLastDuty.cs")
    (tree/"cases.json").write_bytes(json.dumps(proof).encode())
src=(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("{{ROWS}}","\n".join(rows)).rstrip().splitlines()
path=HERE/"combined.patch"
name="src/Reimagined.Runs/JobRangeObject.cs"
path.write_text("\n".join([f"diff --git a/{name} b/{name}","new file mode 100644","--- /dev/null","+++ b/"+name,
                 f"@@ -0,0 +1,{len(src)} @@",*["+"+line for line in src]])+"\n",encoding="utf8",newline="\n")
stack=[HAND/"job-quests/job-quests.patch",HAND/"job-interviews/contacts.patch",HAND/"job-single-contact/single.patch",HAND/"job-search-contact/search.patch",HAND/"job-event-groups/groups.patch",HAND/"job-object-events/objects.patch",HAND/"job-object-sets/sets.patch",HAND/"job-range-events/range.patch",HAND/"job-battle-return/return.patch",HAND/"job-mixed-contact/mixed.patch",HAND/"job-rescue/rescue.patch",HAND/"job-item-pairs/pairs.patch",HAND/"job-split-contacts/split.patch",HAND/"job-callback-contacts/contacts.patch",HAND/"job-say/say.patch",HAND/"job-lookout/look.patch",HAND/"job-single-look/single.patch",HAND/"job-item-counts/counts.patch",HAND/"job-listener-contacts/listeners.patch",HAND/"job-escort-info/escort.patch",HAND/"job-range-rescue/link.patch",HAND/"job-drop-report/drop.patch",HAND/"job-return-targets/targets.patch",HAND/"job-trade-battle/trade.patch",HAND/"job-planner-interview/interview.patch",HAND/"job-headquarters-entry/entry.patch",HAND/"job-talk-rescue/rescue.patch",path]
result=driver.replay(HERE,BASE,stack,setup,["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",driver.BOOK/"quest-exp.json"])
assert result["routes"]==12
(HERE/"verified.json").write_bytes((json.dumps(dict(gaps=gaps,base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
