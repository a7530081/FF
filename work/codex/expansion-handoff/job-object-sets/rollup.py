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
    assert data["result"]==dict(checks=4048,stages=7,credited=82,rejected=3208)
    pending={k for k,r in rows.items()if r["type"]=="unresolved" and not r["capabilities"]}
    assert len(pending)==240
    for x in read(here.parent/"job-object-events/stage-delta.json")["delta"]:
        k=x["quest"],x["sequence"]
        rows[k].update(x)
        if x["capabilities"]:pending.remove(k)
    assert len(pending)==117
    for p in data["proof"]:
        k=tuple(p["identity"][:2])
        pending.remove(k)
        rows[k].pop("gap",None)
        rows[k]["capabilities"]["object-set"]="conditional"
        rows[k]["decision"]="host-object-set"
    for n,s,reason,*rest in data["gaps"]:
        assert (n,s) in pending
        rows[n,s]["gap"]=[reason,*rest]
    assert len(pending)==110
    result=dict(live=False,registered=False,remaining=len(pending),delta=[x for x in catalog if x.get("decision") in ("host-interview","host-contact","host-search","host-event-group","host-object-event","host-object-set") or "gap" in x])
    assert len(result["delta"])==194
    (here/"stage-delta.json").write_bytes((json.dumps(result,indent=2,ensure_ascii=False)+"\n").encode())
    print(len(pending))
if __name__=="__main__":build()
