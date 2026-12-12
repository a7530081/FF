"""Audit a supplied scene index. No game or handler execution."""
import json,subprocess,hashlib
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parents[3]
base="e8c0de7e"
def read(path):
    raw=subprocess.check_output(["git","show",base+":"+path],cwd=root)
    return json.loads(raw),hashlib.sha256(raw).hexdigest()
def verify():
    s,sha=read("data/story/scenes/67699.json")
    ret,retsha=read("work/codex/hw-base/late-returns/verified.json")
    p,=[x for x in ret["plans"] if x["Quest"]==67699]
    assert (p["Stage"],p["Next"],p["Area"])==(2,3,419)
    assert s["questId"]==67699 and s["defines"]["ACTOR20"]["value"]==1016049
    conditions={}
    for h in ["IsAcceptEvent","IsAnnounce"]:
        a,b=s["hooks"][h]["steps"][25:27]
        assert a["args"]==[False] and b["args"]==[True]
        assert a["method"]==b["method"]=="return" and b["condition"].endswith("== SEQ_3 and p3 == ACTOR20")
        assert a["condition"]==b["condition"]+" and 1 <= p1:GetQuestUI8AL(p0:GetQuestId())"
        conditions[h]=[a["i"],b["i"]]
    scenes={x["scene"]:x for x in s["scenes"]}
    def first(x):return next((r["speakerKey"] for r in x["steps"] if r.get("speakerKey")),None)
    hits=[i for i,x in scenes.items() if first(x)=="ALPHINAUD"]
    assert hits==[3,7,24]
    for x in scenes.values():
        assert not any(key in json.dumps(x) for key in ("ACTOR20","1016049","SEQ_3"))
    steps=scenes[24]["steps"]
    places=[s["defines"][steps[i]["args"][0]["define"]]["value"] for i in (0,1)]
    assert places==[6093732,6093733] and steps[95]["method"]=="Menu"
    out=dict(base=base,live=False,registered=False,quest=67699,stage=3,actor=1016049,
        sceneSha256=sha,returnSha256=retsha,hooks=conditions,firstSpeakerLines={i:scenes[i]["lines"] for i in hits},
        scene24Locations=places,chosenScene=None,status="OPEN")
    (here/"verified.json").write_bytes((json.dumps(out,indent=1)+"\n").encode())
    print(hits,conditions)
if __name__=="__main__":
    if not __debug__:raise ValueError()
    verify()
