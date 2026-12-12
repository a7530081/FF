from pathlib import Path
import json
here=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
if not __debug__:raise RuntimeError()
def build():
    data=read(here/"verified.json")
    catalog=read(here.parent/"job-stage-catalog/catalog.json")
    rows={(r["quest"],r["sequence"]):r for r in catalog}
    assert len(rows)==len(catalog)==948
    assert data["result"]==dict(checks=175,routes=5,rejected=120)
    pending={k for k,r in rows.items()if r["type"]=="unresolved" and not r["capabilities"]}
    assert len(pending)==240
    for x in read(here.parent/"job-herb-search/stage-delta.json")["delta"]:
        k=x["quest"],x["sequence"]
        rows[k].update(x)
        if x["capabilities"]:pending.remove(k)
    assert len(pending)==1
    for p in data["proof"]:
        k=tuple(p["identity"][:2])
        pending.remove(k)
        rows[k].pop("gap",None)
        rows[k]["capabilities"]["contest"]="conditional"
        rows[k]["decision"]="host-contest"
    for n,s,reason,*rest in data["gaps"]:
        assert (n,s) in pending
        rows[n,s]["gap"]=[reason,*rest]
    assert len(pending)==0
    result=dict(live=False,registered=False,remaining=len(pending),delta=[x for x in catalog if x.get("decision") in ("host-interview","host-contact","host-search","host-event-group","host-object-event","host-object-set","host-range-event","host-battle-return","host-mixed-contact","host-rescue","host-item-pair","host-split-contact","host-say","host-lookout","host-item-count","host-listener-contact","host-escort-info","host-drop-trade","host-arrival","host-range-object","host-herb-search","host-contest") or "gap" in x])
    assert len(result["delta"])==240
    (here/"stage-delta.json").write_bytes((json.dumps(result,indent=2,ensure_ascii=False)+"\n").encode())
    assert len({(x["quest"],x["sequence"])for x in result["delta"]})==240
    assert all("gap" not in x and "conditional" in x["capabilities"].values() for x in result["delta"])
    print(len(pending))
if __name__=="__main__":build()
