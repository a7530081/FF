from pathlib import Path
from collections import Counter
import hashlib,json
here=Path(__file__).resolve().parent
work=here.parents[1]
def read(p):return json.loads(p.read_bytes())
def run():
    old=read(work/"sb-base/port-ledger/quest-status.json")
    v=read(here/"verified.json")
    rows=[x for era in ["hw","sb","shb","ew","dt"] for x in read(work/old["parent"]/(era+"-quest-status.json"))]
    byid={r["id"]:r for r in rows}
    assert len(rows)==len(byid)==737
    for change in old["delta"]:byid[change["id"]].update(change)
    assert dict(Counter(x["status"] for x in rows),queued=0)==old["counts"] and not any(x["status"]=="queued" for x in rows)
    assert {x["Id"]for x in v["proof"]}=={68829,68852}
    assert v["result"]["paid"]==66 and v["result"]["high"]==0
    assert v["layouts"]["7926356"][:2]==[5,7943706]
    gaps={68829:"筆記、第二答、物件成功之間的派送仍待證",68852:"三個目標各次取得量未證實"}
    delta=[x for x in old["delta"] if x["id"] not in gaps]
    for q,gap in gaps.items():
        assert byid[q]["status"]=="pending"
        change=dict(id=q,status="pending",reference="shb-base/memo-collection",gap=gap,live=False)
        byid[q].update(change)
        delta.append(change)
    counts=Counter(x["status"] for x in rows)
    counts.setdefault("queued",0)
    assert counts==dict(queued=0,pending=23,paid=652,full=46,end=5,open=11)
    (here/"quest-status.json").write_bytes((json.dumps(dict(parent=old["parent"],counts=counts,delta=delta),indent=1,ensure_ascii=False)+"\n").encode())
    print(counts)
if __name__=="__main__":
    if not __debug__:raise ValueError()
    run()
