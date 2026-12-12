"""Static verification only. Never execute lane code or write to the main tree."""
import ast,difflib,hashlib,json,re,subprocess,sys
from pathlib import Path
H=Path(__file__).resolve().parent
R=H.parents[3]
N=H.name
L=R/"work/e27/lanes"/N
def git(*args,stdin=None):
    return subprocess.run(["git",*args],cwd=R,input=stdin,stdout=subprocess.PIPE,check=True).stdout.decode("utf8").replace("\r\n","\n")
def sha(b):return hashlib.sha256(b).hexdigest()
def show(path):return git("show","71cdfea5:"+path)
def diff(path,before,after):
    a="a/"+path
    b="b/"+path
    header="diff --git "+a+" "+b+"\n"
    if not before:
        a="/dev/null"
        header+="new file mode 100644\n"
    return header+"".join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),a,b,n=2)).replace("\n \n","\n\n")
def verify(src,payload,extra):
    assert __debug__
    assert not re.search(r'(?im)^\+.*[a-z]:[\\/]',payload)
    targets=re.findall(r"(?m)^\+\+\+ b/(\S+)$",payload)
    assert len(targets)==len(set(targets)) and targets
    assert all(not p.startswith("/") and ".." not in p.split("/") and "\\" not in p for p in targets)
    raw=payload.encode()
    git("apply","--check","--whitespace=error","-",stdin=raw)
    out=dict(lane=N,live=False,integrated=False,base="c8be4ac6",sourceSha256LF=sha(src.encode()),patchSha256LF=sha(raw),targets=targets,checks=extra)
    for f,b in [("proposal.patch",raw),("verified.json",(json.dumps(out,indent=2)+"\n").encode())]:
        if sys.argv[1:]==["--emit"]:(H/f).write_bytes(b)
        else:assert (H/f).read_bytes().replace(b"\r\n",b"\n")==b
    print(N,len(targets),sha(raw))

from collections import Counter
h=R/"work/codex/expansion-handoff"
sys.path.insert(0,str(h/"duty-batch"))
import verify as b
u=b.module(h/"short-main").u
v=H/"snapshot.json"
if sys.argv[1:]==["--emit"]:
    table=json.loads((L.parent/"arr-quest-status-v2.json").read_bytes())
    old=json.loads(show("work/codex/arr-base/quest-status.json"))
    assert sorted(x["id"]for x in old)==sorted(x["id"]for x in table["quests"])
    counts=Counter(x["state"].split(":")[0] for x in table["quests"])
    assert counts==table["countsByState"] and len(set(x["id"] for x in old))==521
    snapshot=dict(counts=counts,rows=[dict(id=x["id"],state=x["state"],missing=[r for r in x["remaining"] if r.startswith("缺資料")]) for x in table["quests"]])
    v.write_text(json.dumps(snapshot,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
src=v.read_text(encoding="utf8")
snapshot=json.loads(src)
assert Counter(x["state"].split(":")[0] for x in snapshot["rows"])==snapshot["counts"]
ids={x["id"] for x in snapshot["rows"] if x["state"]=="missing-data"}
assert len(ids)==34
quests=u.native("Quest",ids)
ic=u.native("InstanceContent",{5061,5063})
qb=u.native("QuestBattle",{5061,5063})
cf=u.native("ContentFinderCondition",None)
rows=[]
for n in sorted(ids):
    t=quests[n]
    f=R/f"data/story/scenes/{n}.json"
    z=json.loads(f.read_bytes()) if f.exists() else {}
    if z:assert z["questId"]==n
    tab=u.params(t,"QuestParams",50,"ScriptArg")
    calls=[];battles=[]
    for scene in z.get("scenes",[]):
        for s in scene["steps"]:
            method=s.get("method")
            if method in ("QuestOffer","QuestAccepted","QuestReward","QuestCompleted","YesNoQuestBattle","NpcTrade"):
                calls.append([scene["scene"],s["i"],method])
            if method=="YesNoQuestBattle":
                k=s["args"][0]["define"]
                battles.append([scene["scene"],k,tab[k]])
    record=dict(id=n,name=t["Name"],enabled=False,previous=[val for key,val in t.items() if key.startswith("PreviousQuest[") and val],
        level=t["ClassJobLevel[0]"],category=t["ClassJobCategory0"],issuer=t["IssuerStart"],issuerLocation=t["IssuerLocation"],
        target=t["TargetEnd"],gil=t["GilReward"],expFactor=t["ExpFactor"],calls=calls,battlePrompts=battles,
        sceneSha256LF=sha(f.read_text(encoding="utf8").encode()) if z else None)
    if n in (70058,70127):
        content,cfc,area,stage={70058:(5061,867,1052,6),70127:(5063,885,1068,1)}[n]
        assert content==tab["QUESTBATTLE0"] and content not in qb and ic[content]["Column8"]==cfc
        assert [i for i,r in cf.items()if r["Column2"]==1 and r["Column3"]==content]==[cfc] and cf[cfc]["Column1"]==area
        hooks=z["hooks"]["IsAcceptDirectorResult"]["steps"]
        pattern=f"== SEQ_{stage} and p3 == DIRECTOR_RESULT_ID_INSTANCE_CONTENT and ... == QUESTBATTLE0"
        hit,=[r for r in hooks if pattern in r.get("condition","") and r["args"]==[True]]
        record["director"]=dict(stage=stage,content=content,cfc=cfc,area=area,condition=hit["condition"])
    rows.append(record)
doc=dict(enabled=False,register=[],source="third wave missing-data snapshot",rows=rows)
payload=diff("data/original-client/quests/proposals/arr-missing-34.json","",json.dumps(doc,indent=1,ensure_ascii=False)+"\n")
verify(src,payload,dict(counts=snapshot["counts"],rows=len(rows),scenes=sum(bool(x["sceneSha256LF"])for x in rows),
    prompts=sum(len(x["battlePrompts"])for x in rows),directors=sum("director" in x for x in rows)))
