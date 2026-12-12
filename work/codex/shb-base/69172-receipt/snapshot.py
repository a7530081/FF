from pathlib import Path
import json
here=Path("work/codex/shb-base/69172-receipt")
cover=here.parents[1]/"expansion-handoff/receipt-coverage"
def read(p):return json.loads(p.read_text(encoding="utf8"))
v=read(here/"verified.json")
assert v["result"]["paid"]==1 and not v["live"]
rows=read(cover/"shb-quest-status.json")
q,=[p for p in rows if p["id"]==69172]
assert q["status"]=="pending" and q["gap"]=="quiz"
q.update(status="paid",gap=None,reference="shb-base/69172-receipt",additionalEvidence="shb-base/69172-score")
allrows=rows+sum([read(cover/(e+"-quest-status.json")) for e in ["hw","sb","ew","dt"]],[])
from collections import Counter
counts=Counter(r["status"] for r in allrows)
assert len({r["id"] for r in allrows})==737 and counts==dict(paid=299,pending=20,queued=356,full=46,end=5,open=11)
(here/"shb-quest-status.json").write_text(json.dumps(rows,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
print(counts)
