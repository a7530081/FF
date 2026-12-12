from pathlib import Path
from collections import Counter
import hashlib,json
here=Path(__file__).resolve().parent
work=here.parents[1]
def read(p):return json.loads(p.read_bytes())
def run():
    old=read(work/"shb-base/memo-collection/quest-status.json")
    v=read(here/"verified.json")
    rows=[x for era in ["hw","sb","shb","ew","dt"] for x in read(work/old["parent"]/(era+"-quest-status.json"))]
    byid={r["id"]:r for r in rows}
    assert len(rows)==len(byid)==737
    for change in old["delta"]:byid[change["id"]].update(change)
    assert dict(Counter(x["status"] for x in rows),queued=0)==old["counts"] and not any(x["status"]=="queued" for x in rows)
    gaps={68841:"813 斥候位置已核，返區、確認及轉段順序未證",68872:"搬運起點、12 個條件區的重置效果與終點未證",69151:"815 唯一目標已定位，缺當次啟用證明",69167:"814 NPC 與 820 到區順序未證",69185:"物件已定位，槽 2/3、7/8 與轉段未證"}
    assert {x["id"]for x in v["proof"]}==set(gaps)
    assert v["acceptedCandidates"]==13 and v["rejected"]==648
    delta=[x for x in old["delta"] if x["id"] not in gaps]
    for q,gap in gaps.items():
        assert byid[q]["status"]=="pending"
        change=dict(id=q,status="pending",reference="shb-base/dispatch-audit",prior=byid[q]["reference"],gap=gap,live=False)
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
