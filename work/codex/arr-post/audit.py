"""Rebuild the ARR post-release MSQ scope audit from TC Quest/ScenarioTree and repository JSON."""
import hashlib
import json
from collections import Counter
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/"work/codex/hw-base/routes"))
import audit as native

def read(path):
    return json.loads(path.read_bytes())

def dump(name, data):
    (HERE/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf8")

layout=read(ROOT/"tools/story/tc-layout.json")["sheets"]["Quest"]
assert hashlib.sha256((native.EXD/"Quest.exh").read_bytes()).hexdigest()==layout["headerSha256"]
physical={(kind,offset):name for name,kind,offset,_ in native.sheets.named_columns(native.EXD,"Quest",None)[1]}
cols={physical[tuple(pos)]:key for key,pos in layout["fields"].items() if key in ("Name","Expansion","JournalGenre","PreviousQuestJoin") or key.startswith("PreviousQuest.")}
q={i:{cols[c]:v for c,v in row.items() if c in cols} for i,row in native.sheet("Quest",set(cols)).items()}
tree=native.sheet("ScenarioTree",{"Column0","Column6"})
def parents(i):
    return [q[i][f"PreviousQuest.{j}"] for j in range(3) if q[i][f"PreviousQuest.{j}"]]
def by_id(path,key):
    return {v[key]:v for v in read(path)["quests"]}
folder=ROOT/"data/original-client/quests"
msq=by_id(folder/"msq-arr.json","questId")
definition=by_id(folder/"definitions-e25d.json","questId")
loaded=by_id(folder/"playable.json","questId")
arr={v["id"]:v for v in read(ROOT/"work/codex/arr-base/quest-status.json")}
post={i for i in tree if i in q and q[i]["Expansion"]==0 and q[i]["JournalGenre"]==2}
assert len(post)==80 and len(arr)==521 and parents(67116)==[65964]
ancestors=set()
def trace(i):
    if i in post and i not in ancestors:
        ancestors.add(i)
        for p in parents(i): trace(p)
trace(65964)
assert ancestors==post
rows=[]
for i in sorted(post,key=lambda i:(tree[i]["Column6"],i)):
    previous=parents(i)
    join={1:"all",2:"any"}[q[i]["PreviousQuestJoin"]]
    assert [p["id"] for p in msq[i]["requirements"]["previousQuests"]]==previous
    for data in (loaded,definition):
        if i in data:
            assert data[i]["requirements"]["previous"]==previous
            assert data[i]["requirements"]["previousJoin"]==join
    rows.append(dict(id=i,name=q[i]["Name"],order=tree[i]["Column6"],previous=previous,join=join,
        next=sorted(j for j in post|{67116} if i in parents(j)),in521=i in arr,
        proposalStatus=arr.get(i,{}).get("status"),inDefinitions=i in definition,
        inDefaultQuestCatalog=i in loaded,acceptCheckConstants=msq[i]["requirements"]["acceptChecks"]))
external=sorted({p for i in post for p in parents(i)}-post)
branch=[(r["id"],r["next"]) for r in rows if len(r["next"])>1]
merge=[(r["id"],r["previous"]) for r in rows if len(r["previous"])>1]
metrics={"scenarioPost":len(post),"in521":len(post&arr.keys()),"inDefinitions":len(post&definition.keys()),
         "inDefaultQuestCatalog":len(post&loaded.keys()),"missingFromDefault":sorted(post-loaded.keys()),
         "missingDefinitions":sorted(post-definition.keys()),"status":dict(Counter(r["proposalStatus"] for r in rows)),
         "outsidePrevious":external,"fanOut":branch,"merges":merge,"toHW":{"quest":67116,"previous":parents(67116)}}
rejected = read(ROOT/"work/codex/expansion-handoff/verification.json")["postRegistrationProbe"]["rawRejected"]
legacy = read(ROOT/"work/codex/arr-base/10-kill-binding/legacy-name-sync/audit.json")["rows"]
source = {(row["quest"], row["seq"], row["level"]): row for row in legacy}
unresolved = []
for key in sorted(map(int, rejected)):
    slots = {(s["seq"], k["eventEnemy"]["levelRow"]) for s in definition[key]["steps"]
             for k in s.get("kills", []) if k.get("bnpcNameId") is None}
    assert slots
    for seq, level in sorted(slots):
        entry = source[key, seq, level]
        assert entry["decision"] == "no-exact-instance" and not entry["exactPoints"]
        unresolved.append(dict(quest=key, seq=seq, level=level, base=entry["base"], territories=entry["territories"]))
assert external == [70058] and 70058 not in loaded
metrics["rejectedNameSlots"] = unresolved
metrics["externalStart"] = dict(id=70058, name=arr[70058]["name"], reason=arr[70058]["reason"])
dump("scope.json",dict(summary=metrics,quests=rows))
print(json.dumps(metrics, ensure_ascii=False))
