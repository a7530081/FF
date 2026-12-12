from pathlib import Path
from collections import Counter
import hashlib,json
here=Path(__file__).resolve().parent
work=here.parents[1]
def read(p):return json.loads(p.read_bytes())
def run():
    old=read(work/"ew-base/satchel-proof/quest-status.json")
    v=read(here/"verified.json")
    rows=[x for era in ["hw","sb","shb","ew","dt"] for x in read(work/old["parent"]/(era+"-quest-status.json"))]
    byid={r["id"]:r for r in rows}
    assert len(rows)==len(byid)==737
    for change in old["delta"]:byid[change["id"]].update(change)
    assert Counter(x["status"] for x in rows)==old["counts"]
    assert {k:v for k,v in v["result"].items() if k!="retries"}==dict(checks=51000,denied=39960,paid=360,high=0,bridges=120)
    assert {x["Id"] for x in v["proof"]}=={70396,70397,70398}
    delta=list(old["delta"])
    for q in [70396,70397,70398]:
        assert byid[q]["status"]=="queued"
        change=dict(id=q,status="paid",reference="dt-base/voyage-proof",gap=None,live=False)
        byid[q].update(change)
        delta.append(change)
    counts=Counter(x["status"] for x in rows)
    assert counts==dict(queued=57,pending=25,paid=593,full=46,end=5,open=11)
    (here/"quest-status.json").write_bytes((json.dumps(dict(parent=old["parent"],counts=counts,delta=delta),indent=1,ensure_ascii=False)+"\n").encode())
    print(counts)
if __name__=="__main__":
    if not __debug__:raise ValueError()
    run()
