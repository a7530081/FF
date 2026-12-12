"""Reproduce strict load and test proposals only in an isolated committed snapshot."""
from pathlib import Path
import sys,json,subprocess,hashlib
from copy import deepcopy
if not __debug__:raise RuntimeError("assertions required")
here=Path(__file__).resolve().parent
w=here.parents[2]
root=w.parents[1]
base="2e94889"
sys.path.insert(0,str(w/"expansion-handoff/multi-talk-flags"))
import driver
sys.path.insert(0,str(w/'sb-base/68005-intro'))
import verify as m
u=m.u
read=m.read
def dump(v):return json.dumps(v,ensure_ascii=False,indent=1)+"\n"
def save(p,s):p.write_text(s,encoding="utf8",newline="\n")
def blob(p):return json.loads(subprocess.check_output(["git","show",f"{base}:{p}"],cwd=root))
book="data/original-client/quests"
q={x["questId"]:x for x in blob(book+"/definitions-e25d.json")["quests"] if x["questId"] in (66039,65856)}
old=deepcopy(q)
proof=read(w/"live-support/objectives/verified.json")["scripts"]["66039"]
k=q[66039]["steps"][1]["kills"]
assert len(k)==3 and all(a["bnpcNameId"] is None and a["eventEnemy"]["levelRow"]==3952090 for a in k)
assert proof["sheetQty"]==2
assert [(a["slot"],a["level"])for a in proof["enemies"]]==[(1,3952090),(3,3952281),(5,3952286)]
levels=u.native("Level",{3952090,3952281,3952286,3815997})
for a,r in zip(k,proof["enemies"],strict=True):
    key=r["level"]
    row=levels[key]
    assert (row["Object"],row["Territory"],row["Type"])==(r["base"],r["zone"],9)==(187,140,9)
    assert r["nameIdCandidate"]==901 and r["tcName"] and a["bnpcBaseId"]==187
    a.update(bnpcNameId=r["nameIdCandidate"],name=r["tcName"],nameEvidence="INFERRED: A13 "+r["legacyGroup"])
    a["eventEnemy"].update(levelRow=key,placement=dict(levelId=key,territoryId=row["Territory"],mapId=row["Map"],
        position=[row[x] for x in ("X","Y","Z")],yaw=row["Yaw"],radius=row["Radius"],levelType=9,object=row["Object"],eventId=row["EventId"]))
meta=read(w/"expansion-handoff/objective-args/sources.json")["65856"]
raw=(m.ARCH/meta["raw"]).read_bytes()
assert hashlib.sha256(raw).hexdigest()==meta["sha256"]
ops={name:u.instructions(v) for name,v in m.registered(raw).items()}
t=u.native("Quest",{65856})[65856]
assert t["QuestListenerParams[6].Listener"]==levels[3815997]["Object"]==1002947
assert t["QuestListenerParams[6].ActorSpawnSeq"]==t["TodoParams[2].ToDoCompleteSeq"]==3
assert t["TodoParams[2].ToDoLocation[0]"]==3815997 and levels[3815997]["Territory"]==141
assert "_WYSTAN_" in ops["OnScene00015"][11][3] and "_WYSTAN_" in ops["OnScene00016"][79][3]
assert ops["OnScene00017"][0][3]=="YesNoQuestBattle"
third,fourth=q[65856]["steps"][3:5]
assert third["seq"]==3 and third["targetEnpc"][0]["enpcBaseId"]==1002947 and not third["scenes"] and not third["interactions"]
candidate=deepcopy(fourth["interactions"][0])
assert (candidate["headScene"],candidate["actorId"])==(15,1002955)
candidate.update(actorId=1002947,confidence="INFERRED-OPEN",completesStep=False)
third["interactions"]=[candidate]
third["scenes"]=[dict(scene=15,offer=False,accepted=False,reward=False,completed=False)]
assert fourth==old[65856]["steps"][4]
patches=[]
for n,reason in [(66039,"AH sheet 2 vs callback 3; K1 simulation only"),(65856,"Scene 15 conflicts with sequence 4. Observe only; do not dispatch both.")]:
    path=f"{book}/proposals/station-{n}.json"
    doc=dict(enabled=False,registered=False,live=False,open=reason,quests=[q[n]])
    lines=dump(doc).splitlines()
    p=here/f"{n}.patch"
    save(p,f"diff --git a/{path} b/{path}\nnew file mode 100644\n--- /dev/null\n+++ b/{path}\n@@ -0,0 +1,{len(lines)} @@\n"+"".join("+"+line+"\n" for line in lines))
    patches.append(p)
def setup(tree):
    save(tree/"original.json",dump(dict(quests=[old[66039]])))
    for n in q:
        d=read(tree/f"{book}/proposals/station-{n}.json")
        assert d["quests"]==[q[n]] and not any(d[x]for x in ("enabled","registered","live"))
result=driver.replay(here,base,patches,setup)
save(here/"verified.json",dump(dict(base=base,live=False,registered=False,enabled=False,sceneHash=meta["sha256"],result=result)))
print(result)
