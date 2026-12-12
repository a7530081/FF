from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="a210bd5b"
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
 if (n,s['seq']) not in [(69609,3)]:continue
 k=qs[n];t=tc[n]
 src=json.loads(Path(f"data/story/scenes/{n}.json").read_bytes())["source"]
 path=(short.m.ARCH/src["raw"]).resolve()
 assert (short.m.ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
 raw=path.read_bytes()
 ops={a:short.u.instructions(f) for a,f in short.m.registered(raw).items()}
 tab=short.u.params(t,"QuestParams",50,"ScriptArg")


 seq=s["seq"]
 slots=[i for i in range(64) if t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==seq]

 assert not k["enabled"] and slots==[5,6,7,8]
 assert [t[f"QuestListenerParams[{i}].Listener"]for i in [2,5,6,7,8]]==[1036632,5020000,1036634,1036635,1036632]
 assert tab["ACTOR3"]==1036632 and tab["TERRITORYTYPE0"]==971
 assert lv[8777001]==dict(Territory=131,Type=8,Object=1036632)
 assert t["TodoParams[2].ToDoLocation[0]"]==8792120 and lv[8792120]==dict(Territory=971,Type=51,Object=0)
 r=ops["IsAcceptEvent"]
 assert [r[i][3]for i in (35,38,42,49,71,74,77,80,82,85,98,104,110)]==["SEQ_2","ACTOR3","GetQuestUI8AL","GetQuestBitFlag8","SEQ_3","BASE_ID_TERRITORY_TYPE","OBJ_KIND_PC","GetCurrentTerritoryType","TERRITORYTYPE0","GetQuestBitFlag8","ACTOR1","ACTOR2","ACTOR3"]
 assert r[87][2]==1 and r[89][3] is False
 assert ops["IsTodoChecked"][34][3]==ops["GetTodoArgs"][29][3]=="GetQuestUI8AH"
 assert short.m.registered(raw)["IsTodoChecked"].consts[ops["IsTodoChecked"][37][2]-256]==1
 scenes=json.loads(Path(f"data/story/scenes/{n}.json").read_bytes())["scenes"]
 candidates=[]
 for z in scenes:
  if not any(x.get("method")=="YesNo" and "夜遊魂總部" in x.get("text","") for x in z["steps"]):continue
  assert any(x.get("method")=="CancelEventScene" and x.get("condition")=="ret#5 == false" for x in z["steps"])
  assert any(x[3]=="YesNo" for x in ops[z["handler"]])
  candidates.append(z["scene"])
 assert candidates==[4,10,12]
 proof.append(dict(identity=[n,seq],npc=1036632,fromZone=131,place=8777001,toZone=971,marker=8792120,prompts=candidates,hash=short.m.sha256(raw).hexdigest()))
assert len(proof)==1
def setup(tree):
    shutil.copyfile(HAND/"duty-finish/Fixture.cs.in",tree/"src/Reimagined.Runs/AtLastDuty.cs")
    (tree/"cases.json").write_bytes(json.dumps(proof).encode())
src=(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("{{ROWS}}","\n".join(rows)).rstrip().splitlines()
path=HERE/"entry.patch"
name="src/Reimagined.Runs/JobGateEntry.cs"
path.write_text("\n".join([f"diff --git a/{name} b/{name}","new file mode 100644","--- /dev/null","+++ b/"+name,
                 f"@@ -0,0 +1,{len(src)} @@",*["+"+line for line in src]])+"\n",encoding="utf8",newline="\n")
stack=[HAND/"job-quests/job-quests.patch",HAND/"job-interviews/contacts.patch",HAND/"job-single-contact/single.patch",HAND/"job-search-contact/search.patch",HAND/"job-event-groups/groups.patch",HAND/"job-object-events/objects.patch",HAND/"job-object-sets/sets.patch",HAND/"job-range-events/range.patch",HAND/"job-battle-return/return.patch",HAND/"job-mixed-contact/mixed.patch",HAND/"job-rescue/rescue.patch",HAND/"job-item-pairs/pairs.patch",HAND/"job-split-contacts/split.patch",HAND/"job-callback-contacts/contacts.patch",HAND/"job-say/say.patch",HAND/"job-lookout/look.patch",HAND/"job-single-look/single.patch",HAND/"job-item-counts/counts.patch",HAND/"job-listener-contacts/listeners.patch",HAND/"job-escort-info/escort.patch",HAND/"job-range-rescue/link.patch",HAND/"job-drop-report/drop.patch",HAND/"job-return-targets/targets.patch",HAND/"job-trade-battle/trade.patch",HAND/"job-planner-interview/interview.patch",path]
result=driver.replay(HERE,BASE,stack,setup,["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",driver.BOOK/"quest-exp.json"])
assert result["routes"]==3
(HERE/"verified.json").write_bytes((json.dumps(dict(gaps=gaps,base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
