"""Project named Shadowbringers rows, using the Heavensward sheet and stage verifier."""
from collections import Counter
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
sys.path.insert(0,str(WORK/"hw-base/optional-quests"))
import project as hw

def build():
    status=hw.read(WORK/"shb-base/quest-status.json")
    scope={r["id"]:r for r in status}
    native={q:name for q,(name,version) in hw.scan("Quest",[0,2]) if version==3}
    assert scope.keys()==native.keys() and len(scope)==len(status)
    unnamed={q:scope[q]["group"] for q,name in native.items() if not name}
    named={q for q,name in native.items() if name}
    assert all(native[q]==scope[q]["name"] for q in native)
    claimed=hw.existing()
    todo=sorted(named-claimed.keys())
    rows=hw.rows("Quest",hw.fields(),set(todo))
    book=[];index={}
    for q in todo:
        raw=hw.read(hw.ROOT/f"data/story/quests/quests/{q}.json")
        quest=hw.check_and_project(q,raw,rows[q])
        if "previous" in scope[q]:assert quest["requirements"]["previous"]==scope[q]["previous"]
        assert raw["scenarioTree"] is None
        book.append(quest)
        index[q]=dict(group=scope[q]["group"],steps=len(quest["steps"]),unresolved=sum(t["type"]=="unresolved" for t in quest["steps"]),
                      rewardType=quest["nativeItemRewardType"],open=quest["openReasons"])
    referenced={i["itemId"] for quest in book for key in ("items","optionalItems") for i in quest["rewards"][key]}
    items=hw.rows("Item",["Name"],referenced)
    for quest in book:
        for key in ("items","optionalItems"):
            assert all(i["name"]==items[i["itemId"]]["Name"] for i in quest["rewards"][key])
    excluded={q:sorted(claimed[q]) for q in sorted(named&claimed.keys())}
    assert len(native)==749 and len(unnamed)==22 and len(named)==727 and len(book)==545 and len(excluded)==182
    return dict(registered=False,count=len(book),quests=book),dict(excluded=excluded,unnamed=unnamed,new=index)
