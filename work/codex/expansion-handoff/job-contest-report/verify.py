from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="259e2005"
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
 if (n,s['seq']) not in [(70393,4)]:continue
 k=qs[n];t=tc[n]
 src=json.loads(Path(f"data/story/scenes/{n}.json").read_bytes())["source"]
 path=(short.m.ARCH/src["raw"]).resolve()
 assert (short.m.ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
 raw=path.read_bytes()
 ops={a:short.u.instructions(f) for a,f in short.m.registered(raw).items()}
 tab=short.u.params(t,"QuestParams",50,"ScriptArg")


 seq=s["seq"]
 slots=[i for i in range(64) if t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==seq]

 assert not k["enabled"] and tab["ITEM2"]==2003502 and tab["ITEM3"]==2003501
 assert tab["ACTOR4"]==t["QuestListenerParams[28].Listener"]==1049802 and 28 in slots
 assert lv[10407026]==dict(Object=1049802,Type=8,Territory=613)
 assert lv[10407486]==dict(Object=1049803,Type=8,Territory=628) and tab["ACTOR3"]==1049803
 v=ops["IsAcceptEvent"]
 assert [v[i][3]for i in (264,267,271,278)]==["SEQ_4","ACTOR4","GetQuestUI8AL","GetQuestBitFlag8"]
 assert v[270][2]==v[280][2]==1
 v=ops["GetEventItems"]
 for i,tag in [(54,"SEQ_4"),(70,"SEQ_FINISH")]:
  assert [v[i+j][3]for j in (0,4,5,9,10)]==[tag,"ITEM3","GetQuestUI8BH","ITEM2","GetQuestUI8BL"]
 r=ops["OnScene00041"]
 assert r[0][3]=="GetNumOfItems" and r[1][3]=="ITEM2"
 assert [r[i]for i in (57,66,68)]==[("LE",0,275,3),("LE",0,3,277),("LE",0,278,3)]
 assert [short.m.registered(raw)["OnScene00041"].consts[i]for i in (19,21,22)]==[8,7,6]
 assert all(r[i][3].endswith("_"+str(code)) for i,code in ((62,113),(73,112),(80,111)))
 v=ops["getNpcTradeItemInfo"]
 assert [v[i][3] for i in (23,26,30)]==["SEQ_FINISH","ACTOR3","ITEM3"] and v[31][2]==1
 assert all(x[3]!="ITEM2" for x in v) and ops["OnScene00045"][40][3]=="NpcTrade"
 proof.append(dict(identity=[n,seq],hash=short.m.sha256(raw).hexdigest(),countItem=tab["ITEM2"],tradeItem=tab["ITEM3"],compare=[8,7,6],lines=[113,112,111]))
assert len(proof)==1
def setup(tree):
    shutil.copyfile(HAND/"duty-finish/Fixture.cs.in",tree/"src/Reimagined.Runs/AtLastDuty.cs")
    (tree/"cases.json").write_bytes(json.dumps(proof).encode())
src=(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("{{ROWS}}","\n".join(rows)).rstrip().splitlines()
path=HERE/"contest.patch"
name="src/Reimagined.Runs/JobContest.cs"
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
anchors=['    public SortedSet<long>? Credited { get; set; }\n','        if (st is null || st.Type != "report") return "not-ready";\n']
additions=['    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]\n    public RunService.JobDrop? AwaitingJobTrade { get; set; }\n','        if (q.Id==70392 && p.AwaitingJobTrade is not null) return "pending-job-trade";\n']
for a,before in zip(anchors,additions):
 assert old.count(a)==1
 old=old.replace(a,a+before)
append(client,old,additions[0],additions[0].replace("JobDrop? AwaitingJobTrade","Contest? PendingContest"))
append(client,old,additions[1],additions[1].replace("70392","70393").replace("AwaitingJobTrade","PendingContest"))
path.write_bytes(path.read_bytes().replace(b"\n \n",b"\n\n"))
stack=[HAND/"job-quests/job-quests.patch",HAND/"job-interviews/contacts.patch",HAND/"job-single-contact/single.patch",HAND/"job-search-contact/search.patch",HAND/"job-event-groups/groups.patch",HAND/"job-object-events/objects.patch",HAND/"job-object-sets/sets.patch",HAND/"job-range-events/range.patch",HAND/"job-battle-return/return.patch",HAND/"job-mixed-contact/mixed.patch",HAND/"job-rescue/rescue.patch",HAND/"job-item-pairs/pairs.patch",HAND/"job-split-contacts/split.patch",HAND/"job-callback-contacts/contacts.patch",HAND/"job-say/say.patch",HAND/"job-lookout/look.patch",HAND/"job-single-look/single.patch",HAND/"job-item-counts/counts.patch",HAND/"job-listener-contacts/listeners.patch",HAND/"job-escort-info/escort.patch",HAND/"job-range-rescue/link.patch",HAND/"job-drop-report/drop.patch",HAND/"job-return-targets/targets.patch",HAND/"job-trade-battle/trade.patch",HAND/"job-planner-interview/interview.patch",HAND/"job-headquarters-entry/entry.patch",HAND/"job-talk-rescue/rescue.patch",HAND/"job-range-objects/combined.patch",HAND/"job-herb-search/herbs.patch",path]
result=driver.replay(HERE,BASE,stack,setup,["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",driver.BOOK/"quest-exp.json"])
assert result["routes"]==5
(HERE/"verified.json").write_bytes((json.dumps(dict(gaps=gaps,base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
