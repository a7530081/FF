from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="fa4d6848"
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
 if (n,s['seq']) not in [(70387,6)]:continue
 k=qs[n];t=tc[n]
 src=json.loads(Path(f"data/story/scenes/{n}.json").read_bytes())["source"]
 path=(short.m.ARCH/src["raw"]).resolve()
 assert (short.m.ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
 raw=path.read_bytes()
 ops={a:short.u.instructions(f) for a,f in short.m.registered(raw).items()}
 tab=short.u.params(t,"QuestParams",50,"ScriptArg")


 seq=s["seq"]
 slots=[i for i in range(64) if t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==seq]

 assert not k["enabled"] and slots==list(range(25,31)) and s["todos"][0]["qty"]==3
 points=[]
 for j in range(3):
  obj=tab[f"EOBJECT{j}"]
  assert t[f"QuestListenerParams[{25+j}].Listener"]==obj==2013573+j
  place=10208572+j
  marker=t[f"TodoParams[5].ToDoLocation[{j}]"]
  assert lv[place]==dict(Object=obj,Territory=612,Type=45)
  assert lv[marker]==dict(Object=0,Territory=612,Type=51)
  for f,off in (("IsAcceptEvent",233),("IsAnnounce",278)):
   r=ops[f];i=off+21*j
   assert r[i][3]==f"EOBJECT{j}"
   if j<2:assert r[i+4][3]==["GetQuestUI8BH","GetQuestUI8AL"][j]
   p=i+(11 if j<2 else 3)
   assert r[p][3]=="GetQuestBitFlag8" and r[p+2][2]==j+1
  point=[obj,25+j,place,marker,j+1]
  points.append(point)
  rows.append("        ("+",".join(map(str,point))+"),")
 assert tab["ENEMY0"]==t["QuestListenerParams[28].ConditionValue"]==10208575
 assert lv[10208575]==dict(Object=17641,Territory=612,Type=9) and t["QuestListenerParams[28].Listener"]==17641
 assert ops["IsAcceptEvent"][288][3]==ops["IsAnnounce"][333][3]=="ENEMY0"
 assert [ops["OnScene00038"][i][3]for i in (0,6,14)]==["IsBattleNpcOwner","IsBattleNpcTriggerOwner","LogMessage"]
 assert ops["IsTodoChecked"][67][3]==ops["GetTodoArgs"][-22][3]=="GetQuestUI8AH"
 assert ops["GetTodoArgs"][-19][2]==3 and tab["ITEM0"]==2003478
 assert [ops["GetEventItems"][i][3]for i in [35,39,40,46,50,51]]==["SEQ_6","ITEM0","GetQuestUI8CH","SEQ_7","ITEM0","GetQuestUI8BH"]
 proof.append(dict(identity=[n,seq],points=points,item=tab["ITEM0"],hash=short.m.sha256(raw).hexdigest()))
assert len(proof)==1
def setup(tree):
    shutil.copyfile(HAND/"duty-finish/Fixture.cs.in",tree/"src/Reimagined.Runs/AtLastDuty.cs")
    (tree/"cases.json").write_bytes(json.dumps(proof).encode())
src=(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("{{ROWS}}","\n".join(rows)).rstrip().splitlines()
path=HERE/"herbs.patch"
name="src/Reimagined.Runs/JobHerbs.cs"
path.write_text("\n".join([f"diff --git a/{name} b/{name}","new file mode 100644","--- /dev/null","+++ b/"+name,
                 f"@@ -0,0 +1,{len(src)} @@",*["+"+line for line in src]])+"\n",encoding="utf8",newline="\n")
stack=[HAND/"job-quests/job-quests.patch",HAND/"job-interviews/contacts.patch",HAND/"job-single-contact/single.patch",HAND/"job-search-contact/search.patch",HAND/"job-event-groups/groups.patch",HAND/"job-object-events/objects.patch",HAND/"job-object-sets/sets.patch",HAND/"job-range-events/range.patch",HAND/"job-battle-return/return.patch",HAND/"job-mixed-contact/mixed.patch",HAND/"job-rescue/rescue.patch",HAND/"job-item-pairs/pairs.patch",HAND/"job-split-contacts/split.patch",HAND/"job-callback-contacts/contacts.patch",HAND/"job-say/say.patch",HAND/"job-lookout/look.patch",HAND/"job-single-look/single.patch",HAND/"job-item-counts/counts.patch",HAND/"job-listener-contacts/listeners.patch",HAND/"job-escort-info/escort.patch",HAND/"job-range-rescue/link.patch",HAND/"job-drop-report/drop.patch",HAND/"job-return-targets/targets.patch",HAND/"job-trade-battle/trade.patch",HAND/"job-planner-interview/interview.patch",HAND/"job-headquarters-entry/entry.patch",HAND/"job-talk-rescue/rescue.patch",HAND/"job-range-objects/combined.patch",path]
result=driver.replay(HERE,BASE,stack,setup,["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",driver.BOOK/"quest-exp.json"])
assert result["routes"]==6
(HERE/"verified.json").write_bytes((json.dumps(dict(gaps=gaps,base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
