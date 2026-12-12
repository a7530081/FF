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
    assert data["result"]==dict(checks=1061,stages=24,rejected=660)
    pending={k for k,r in rows.items()if r["type"]=="unresolved" and not r["capabilities"]}
    assert len(pending)==240
    for x in read(here.parent/"job-drop-report/stage-delta.json")["delta"]:
        k=x["quest"],x["sequence"]
        rows[k].update(x)
        if x["capabilities"]:pending.remove(k)
    assert len(pending)==11
    for p in data["proof"]:
        k=tuple(p["identity"][:2])
        pending.remove(k)
        rows[k].pop("gap",None)
        rows[k]["capabilities"]["arrival" if k[0]==69613 else "battle-return"]="conditional"
        rows[k]["decision"]="host-arrival" if k[0]==69613 else "host-battle-return"
    for n,s,reason,*rest in data["gaps"]:
        assert (n,s) in pending
        rows[n,s]["gap"]=[reason,*rest]
    assert len(pending)==8
    result=dict(live=False,registered=False,remaining=len(pending),delta=[x for x in catalog if x.get("decision") in ("host-interview","host-contact","host-search","host-event-group","host-object-event","host-object-set","host-range-event","host-battle-return","host-mixed-contact","host-rescue","host-item-pair","host-split-contact","host-say","host-lookout","host-item-count","host-listener-contact","host-escort-info","host-drop-trade","host-arrival") or "gap" in x])
    assert len(result["delta"])==240
    (here/"stage-delta.json").write_bytes((json.dumps(result,indent=2,ensure_ascii=False)+"\n").encode())
    print(len(pending))
if __name__=="__main__":build()
