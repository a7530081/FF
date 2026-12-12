from pathlib import Path
from collections import Counter
import hashlib,json
here=Path(__file__).resolve().parent
work=here.parents[1]
def read(p):return json.loads(p.read_bytes())
def run():
    old=read(work/"shb-base/dispatch-audit/quest-status.json")
    v=read(here/"verified.json")
    rows=[x for era in ["hw","sb","shb","ew","dt"] for x in read(work/old["parent"]/(era+"-quest-status.json"))]
    byid={r["id"]:r for r in rows}
    assert len(rows)==len(byid)==737
    for change in old["delta"]:byid[change["id"]].update(change)
    assert dict(Counter(x["status"] for x in rows),queued=0)==old["counts"] and not any(x["status"]=="queued" for x in rows)
    gaps={69916:"962 目標已定位，啟用條件未證",69971:"四組各三位置已分開，正確選擇未證",69987:"兩目標已分開，效果來源未證",69996:"960 末段兩目標已分離，結算事件未證"}
    assert {x["id"]for x in v["proof"]}==set(gaps)
    assert v["acceptedCandidates"]==17 and v["rejected"]==1071
    delta=[x for x in old["delta"] if x["id"] not in gaps]
    for q,gap in gaps.items():
        assert byid[q]["status"]=="pending"
        change=dict(id=q,status="pending",reference="ew-base/dispatch-audit",prior=byid[q]["reference"],gap=gap,live=False)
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
