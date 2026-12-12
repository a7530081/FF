from pathlib import Path
from collections import Counter
import hashlib,json
here=Path(__file__).resolve().parent
work=here.parents[1]
def read(p):return json.loads(p.read_bytes())
def run():
    old=read(work/"dt-base/lab-objects/quest-status.json")
    v=read(here/"verified.json")
    rows=[x for era in ["hw","sb","shb","ew","dt"] for x in read(work/old["parent"]/(era+"-quest-status.json"))]
    byid={r["id"]:r for r in rows}
    assert len(rows)==len(byid)==737
    for change in old["delta"]:byid[change["id"]].update(change)
    assert dict(Counter(x["status"] for x in rows),queued=0)==old["counts"] and not any(x["status"]=="queued" for x in rows)
    assert v["quest"]==67151 and v["result"]["paid"]==6 and v["result"]["victories"]==12
    assert v["layouts"][1][:6]==[398,"QST_HeaVna314",33500,5941705,45,2006423]
    delta=[x for x in old["delta"] if x["id"]!=67151]
    for q in [67151]:
        assert byid[q]["status"]=="pending"
        change=dict(id=q,status="paid",reference="hw-base/67151-layout",gap="啟用狀態與場景 30 同場派送待驗",live=False)
        byid[q].update(change)
        delta.append(change)
    counts=Counter(x["status"] for x in rows)
    counts.setdefault("queued",0)
    assert counts==dict(queued=0,pending=25,paid=650,full=46,end=5,open=11)
    (here/"quest-status.json").write_bytes((json.dumps(dict(parent=old["parent"],counts=counts,delta=delta),indent=1,ensure_ascii=False)+"\n").encode())
    print(counts)
if __name__=="__main__":
    if not __debug__:raise ValueError()
    run()
