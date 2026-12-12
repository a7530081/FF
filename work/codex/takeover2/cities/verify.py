from pathlib import Path
import json,re
h=Path(__file__).resolve().parent
root=h.parents[3]
q=root/"data/original-client/quests"
src=(h/"STATUS.md").read_text(encoding="utf8")
ref=(h.parents[1]/"live-support/cities/live-batch.md").read_text(encoding="utf8")
def rows(s):
    return [r.split("|")[1:-1] for r in s.splitlines() if re.match(r"^\|\d+\|\d{5} ",r)]
a=rows(src)
assert len(a)==30 and [x[:3] for x in a]==[x[:3] for x in rows(ref)]
assert [int(x[0])for x in a]==list(range(1,11))*3
book={k["questId"] for k in json.loads((q/"playable.json").read_bytes())["quests"]}
counts=[0,0,0]
for i,title,place,switch,gap,observe in a:
    n=int(title[:5])
    expected=0 if n in book else 1 if (q/f"trial/{n}.json").exists() else 2
    assert expected==(2 if switch.startswith("未列") else 1 if switch.startswith("試驗") else 0),(n,switch)
    assert observe and gap and place
    counts[expected]+=1
assert "110/300" in src and "OF_QUEST_TRADE_MULTI" in src
print(counts)
