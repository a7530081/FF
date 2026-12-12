from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="ebdf5ee4"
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
 if (n,s['seq']) not in [(70392,4)]:continue
 k=qs[n];t=tc[n]
 src=json.loads(Path(f"data/story/scenes/{n}.json").read_bytes())["source"]
 path=(short.m.ARCH/src["raw"]).resolve()
 assert (short.m.ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
 raw=path.read_bytes()
 ops={a:short.u.instructions(f) for a,f in short.m.registered(raw).items()}
 tab=short.u.params(t,"QuestParams",50,"ScriptArg")


 seq=s["seq"]
 slots=[i for i in range(64) if t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==seq]

 assert not k["enabled"] and s["todos"][0]["qty"]==1
 assert tab["EVENTRANGE0"]==10386763
 assert tab["ENEMY0"]==10401949 and tab["ACTOR3"]==1049800 and tab["ITEM0"]==2003499
 for i,obj,typ in [(10386763,5000000,49),(10401949,17628,9),(10386716,1049800,8),(10386796,0,51)]:
  assert lv[i]==dict(Object=obj,Territory=155,Type=typ)
 for i,obj,pos in [(14,5000000,10386763),(15,17628,10401949)]:
  assert i in slots and t[f"QuestListenerParams[{i}].Listener"]==obj and t[f"QuestListenerParams[{i}].ConditionValue"]==pos
 assert t["TodoParams[3].ToDoLocation[0]"]==10386796
 assert k["steps"][-1]["targetEnpc"][0]["enpcBaseId"]==1049800 and k["steps"][-1]["seq"]==255
 v=ops["IsTodoChecked"]
 assert v[43][3]==3 and v[45][3]=="GetQuestBitFlag8" and v[47][2]==1
 v=ops["IsAcceptEvent"]
 assert [v[i][3]for i in (149,152,155,165,169)]==["SEQ_4","EVENTRANGE0","GetQuestBitFlag8","ENEMY0","GetQuestUI8AL"]
 assert v[168][2]==1
 v=ops["GetEventItems"]
 assert [v[i][3]for i in (25,29,30,36,40,41)]==["SEQ_4","ITEM0","GetQuestUI8BH","SEQ_FINISH","ITEM0","GetQuestUI8BH"]
 v=ops["getNpcTradeItemInfo"]
 assert [v[i][3]for i in (23,26,30)]==["SEQ_FINISH","ACTOR3","ITEM0"] and v[31][2]==1
 assert [ops["OnScene00025"][i][3]for i in (25,37)]==["SetNpcTradeItem","NpcTrade"]
 assert [x[3]for x in ops["OnScene00026"]if x[3]in ("QuestReward","QuestCompleted")]==["QuestReward","QuestCompleted"]
 proof.append(dict(identity=[70392,4],hash=short.m.sha256(raw).hexdigest(),trade=25,reward=26,item=tab["ITEM0"]))
assert len(proof)==1
def setup(tree):
    shutil.copyfile(HAND/"duty-finish/Fixture.cs.in",tree/"src/Reimagined.Runs/AtLastDuty.cs")
    (tree/"cases.json").write_bytes(json.dumps(proof).encode())
src=(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("{{ROWS}}","\n".join(rows)).rstrip().splitlines()
path=HERE/"drop.patch"
name="src/Reimagined.Runs/JobDropReport.cs"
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
append(client,old,"    public SortedSet<long>? Credited { get; set; }\n","    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]\n    public RunService.JobDrop? AwaitingJobTrade { get; set; }\n")
append(client,old,'        if (st is null || st.Type != "report") return "not-ready";\n','        if (q.Id==70392 && p.AwaitingJobTrade is not null) return "pending-job-trade";\n')
path.write_bytes(path.read_bytes().replace(b"\n \n",b"\n\n"))
stack=[HAND/"job-quests/job-quests.patch",HAND/"job-interviews/contacts.patch",HAND/"job-single-contact/single.patch",HAND/"job-search-contact/search.patch",HAND/"job-event-groups/groups.patch",HAND/"job-object-events/objects.patch",HAND/"job-object-sets/sets.patch",HAND/"job-range-events/range.patch",HAND/"job-battle-return/return.patch",HAND/"job-mixed-contact/mixed.patch",HAND/"job-rescue/rescue.patch",HAND/"job-item-pairs/pairs.patch",HAND/"job-split-contacts/split.patch",HAND/"job-callback-contacts/contacts.patch",HAND/"job-say/say.patch",HAND/"job-lookout/look.patch",HAND/"job-single-look/single.patch",HAND/"job-item-counts/counts.patch",HAND/"job-listener-contacts/listeners.patch",HAND/"job-escort-info/escort.patch",HAND/"job-range-rescue/link.patch",path]
result=driver.replay(HERE,BASE,stack,setup,["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",driver.BOOK/"quest-exp.json"])
assert result["routes"]==1
(HERE/"verified.json").write_bytes((json.dumps(dict(gaps=gaps,base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
