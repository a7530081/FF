from pathlib import Path
from collections import Counter
import hashlib,json
here=Path(__file__).resolve().parent
work=here.parents[1]
def read(p):return json.loads(p.read_bytes())
def run():
    old=read(work/"sb-base/east-receipts/quest-status.json")
    v=read(here/"verified.json")
    rows=[x for era in ["hw","sb","shb","ew","dt"] for x in read(work/old["parent"]/(era+"-quest-status.json"))]
    byid={r["id"]:r for r in rows}
    assert len(rows)==len(byid)==737
    for change in old["delta"]:byid[change["id"]].update(change)
    assert Counter(x["status"] for x in rows)==old["counts"]
    v["quests"]=[x["Quest"] for x in v["plans"]]
    assert v["result"]["expired"]==2 and len(v["quests"])==3 and v["result"]["paid"]==2 and v["result"]["held"]==1
    assert hashlib.sha256((here/"returns.patch").read_text(encoding="utf8").encode()).hexdigest()==v["sha256"]
    delta=list(old["delta"])
    for q in v["quests"]:
        assert byid[q]["status"]=="queued"
        change=dict(id=q,status="pending" if q==68721 else "paid",reference="sb-base/tail-receipts",gap="第 2 段兩名 NPC 與兩次到區先後缺證" if q==68721 else None,live=False)
        byid[q].update(change)
        delta.append(change)
    counts=Counter(x["status"] for x in rows)
    assert counts==dict(queued=316,pending=22,paid=337,full=46,end=5,open=11)
    (here/"quest-status.json").write_bytes((json.dumps(dict(parent=old["parent"],counts=counts,delta=delta),indent=1,ensure_ascii=False)+"\n").encode())
    print(counts)
if __name__=="__main__":
    if not __debug__:raise ValueError()
    run()
