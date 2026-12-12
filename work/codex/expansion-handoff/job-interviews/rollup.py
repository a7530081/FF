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
    assert data["result"]==dict(checks=3832,routes=13,items=52,rejected=2077,stages=19,orders=101,visits=297)
    pending={k for k,r in rows.items()if r["type"]=="unresolved" and not r["capabilities"]}
    assert len(pending)==240
    for p in data["proof"]:
        k=p["quest"],p["stage"]
        pending.remove(k)
        rows[k]["capabilities"]["interview"]="conditional"
        rows[k]["decision"]="host-interview"
    for n,s,reason,*rest in data["gaps"]:
        assert (n,s) in pending
        rows[n,s]["gap"]=[reason,*rest]
    assert len(pending)==221
    result=dict(live=False,registered=False,remaining=len(pending),delta=[x for x in catalog if x.get("decision")=="host-interview" or "gap" in x])
    assert len(result["delta"])==24
    (here/"stage-delta.json").write_bytes((json.dumps(result,indent=2,ensure_ascii=False)+"\n").encode())
    print(len(pending))
if __name__=="__main__":build()
