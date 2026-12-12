"""Derive a delta over the last combined replay without modifying the historical rows."""
import json,hashlib
from pathlib import Path
from collections import Counter
here=Path(__file__).resolve().parent
work=here.parents[1]
def read(p):return json.loads(p.read_bytes())
def run():
    base=work/"expansion-handoff/snow-e27"
    rows=[x for era in ["hw","sb","shb","ew","dt"] for x in read(base/(era+"-quest-status.json"))]
    assert len(rows)==len({x["id"] for x in rows})==737
    v=read(here/"verified.json")
    assert v["held"]==[67894] and v["result"]["paid"]==1 and v["result"]["total"]==2500
    assert v["sha256"]==hashlib.sha256((here/"returns.patch").read_text(encoding="utf8").encode()).hexdigest()
    assert read(here.parent/"67699-dispatch/verified.json")["chosenScene"] is None
    assert read(here.parent/"late-endpoints/verified.json")["forcedReportStage"]
    changes={
        67699:("67699-dispatch","第三段缺同場派送"),
        67775:("late-endpoints","交件段獨立建立，缺連續流程"),
        67885:("closing-returns",None),
        67894:("closing-returns","第二段抵達與 NPC 先後未證實")}
    delta=[]
    for r in rows:
        if r["id"] not in changes:continue
        ref,gap=changes[r["id"]]
        assert r["status"]=="queued" and not r["live"]
        r.update(status="pending" if gap else "paid",reference="hw-base/"+ref,gap=gap)
        delta.append({k:r[k] for k in ["id","status","gap","reference","live"]})
    counts=Counter(x["status"] for x in rows)
    assert counts==dict(queued=329,pending=20,paid=326,full=46,end=5,open=11)
    (here/"quest-status.json").write_bytes((json.dumps(dict(parent="expansion-handoff/snow-e27",counts=counts,delta=delta),indent=1,ensure_ascii=False)+"\n").encode())
    print(counts)
if __name__=="__main__":
    if not __debug__:raise ValueError()
    run()
