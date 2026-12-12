from pathlib import Path
from collections import Counter
import hashlib,json
here=Path(__file__).resolve().parent
work=here.parents[1]
def read(p):return json.loads(p.read_bytes())
def run():
    old=read(work/"hw-base/closing-returns/quest-status.json")
    v=read(here/"verified.json")
    rows=[x for era in ["hw","sb","shb","ew","dt"] for x in read(work/old["parent"]/(era+"-quest-status.json"))]
    byid={r["id"]:r for r in rows}
    assert len(rows)==len(byid)==737
    for change in old["delta"]:byid[change["id"]].update(change)
    assert Counter(x["status"] for x in rows)==old["counts"]
    assert v["result"]["expired"]==len(v["quests"])==5 and v["result"]["paid"]==16
    for key in v["patches"]:
        path=work/key
        assert hashlib.sha256(path.read_text(encoding="utf8").encode()).hexdigest()==v["sha256LF"][path.name]
    delta=list(old["delta"])
    for q in v["quests"]:
        assert byid[q]["status"]=="queued"
        change=dict(id=q,status="paid",reference="sb-base/battle-receipts",gap=None,live=False)
        byid[q].update(change)
        delta.append(change)
    counts=Counter(x["status"] for x in rows)
    assert counts==dict(queued=324,pending=20,paid=331,full=46,end=5,open=11)
    (here/"quest-status.json").write_bytes((json.dumps(dict(parent=old["parent"],counts=counts,delta=delta),indent=1,ensure_ascii=False)+"\n").encode())
    print(counts)
if __name__=="__main__":
    if not __debug__:raise ValueError()
    run()
