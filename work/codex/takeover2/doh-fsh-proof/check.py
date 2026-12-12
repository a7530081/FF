"""Read local decoded events and compare the replacement patch without importing lane code."""
import hashlib,json,re,sys
from pathlib import Path
H=Path(__file__).resolve().parent
R=H.parents[3]
def read(p):return p.read_text(encoding="utf-8-sig")
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
if not __debug__:raise RuntimeError()
patch=read(H.parent/"doh-FSH/doh-FSH.patch")
def file(tail):
    part=patch.split("+++ b/data/original-client/quests/e27-doh-FSH/"+tail+".json\n")
    assert len(part)==2
    return json.loads("\n".join(x[1:] for x in part[1].split("\ndiff --git ")[0].splitlines() if x.startswith("+")))
out=dict(enabled=False,registered=False,live=False,patchSHA256LF=sha(patch),quests=[])
for n in (66670,66643):
    raw=read(R/f"data/story/scenes/{n}.json")
    d=json.loads(raw)
    q=file(str(n))["quest"]
    plan=file("scenes/"+str(n))
    for k in ("name","nativeId","questId"):assert d[k]==q[k]==plan[k]
    scenes={s["scene"]:s["steps"] for s in d["scenes"]}
    assert len(scenes)==len(d["scenes"])
    def events(i,m):return [x for x in scenes[i] if x.get("method")==m]
    def cond(i,m):
        x,=events(i,m)
        return x.get("condition")
    if n==66670:
        assert list(scenes)==[0] and not q["requirements"]["previous"]
        assert cond(0,"YesNo")=="0 <= p1:GetClassLevel(CLASS_JOB_BLACKSMITH)"
        assert any("ret#7 == true and p1:IsQuestAcceptQualified" in x.get("condition","") for x in scenes[0])
        assert events(0,"return")[0]["args"]==[{"select":{"if":cond(0,"YesNo"),"then":{"result":7},"else":False}}]
        assert not any(events(0,m) for m in ("QuestOffer","QuestCompleted","QuestReward","QuestAccepted"))
        expected=[(0,1000859,0)]
    else:
        assert q["requirements"]["previous"]==[66670]
        assert list(scenes)==[0,1,2] and [x["method"] for x in scenes[1]]==["return"] and events(1,"return")[0]["args"]==[]
        assert cond(0,"QuestAccepted")=="ret#2"
        assert [(x.get("condition"),x["args"]) for x in events(0,"return")]==[("ret#2",[1]),("not (ret#2)",[0]),(None,[])]
        assert cond(2,"QuestReward")=="ret#7 == true"
        assert cond(2,"QuestCompleted")==events(2,"return")[0]["condition"]=="ret#7 == true and ret#18"
        expected=[(0,1000859,0),(255,1000857,2)]
    assert [(x["sequence"],x["actor"]["id"],x["headScene"]) for x in plan["interactions"]]==expected
    for seq,actor,i in expected:
        assert q["issuer" if seq==0 else "receiver"]["enpcBaseId"]==actor
    out["quests"].append(dict(id=n,name=d["name"],sourceSHA256LF=sha(raw),candidate=expected,events={i:[{k:x[k] for k in ("method","i","condition","args") if k in x and (k!="args" or x["method"]=="return")} for x in steps if x.get("method") in ("YesNo","QuestOffer","QuestAccepted","QuestReward","QuestCompleted","return")] for i,steps in scenes.items()}))
result=json.dumps(out,ensure_ascii=False,indent=2)+"\n"
path=H/"scene-proof.json"
if sys.argv[1:]==["--emit"]:path.write_bytes(result.encode())
else:assert read(path)==result
print("2 quests, 4 scenes, 3 candidate bindings")
