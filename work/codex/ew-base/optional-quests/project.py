"""Rebuild the unregistered Endwalker book; only this edition's directory stores outputs."""
import importlib.util,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
ROOT=WORK.parents[1]
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
shared=load("ew_optional_shared",WORK/"hw-base/optional-quests/project.py")
def read(path):return json.loads(path.read_bytes())
def build():
    raw_scope=read(WORK/"ew-base/quest-status.json")
    status={r["id"]:r for r in raw_scope};assert len(status)==len(raw_scope)
    raw={q:name for q,(name,ex) in shared.scan("Quest",[0,2]) if ex==4}
    named={q:name for q,name in raw.items() if name}
    absent={q for q in status if q not in named}
    assert absent=={70320} and raw[70320]==status[70320]["name"]=="" and not named.keys()-status.keys()
    prior=shared.existing()
    ids=set(named)-set(prior)
    native=shared.rows("Quest",shared.fields(),ids)
    book=[];manifest={}
    for q in sorted(ids):
        story=read(ROOT/f"data/story/quests/quests/{q}.json")
        try:r=shared.check_and_project(q,story,native[q])
        except Exception as exc:raise ValueError(f"quest {q} failed") from exc
        assert r["name"]==status[q]["name"]
        if "previous" in status[q]:assert status[q]["previous"]==r["requirements"]["previous"]
        book.append(r)
        manifest[q]=dict(group=status[q]["group"],steps=len(r["steps"]),nativeRewardType=r["nativeItemRewardType"],
                         unresolved=sum(s["type"]=="unresolved" for s in r["steps"]),open=r["openReasons"])
    ids={v["itemId"] for r in book for k in ("items","optionalItems") for v in r["rewards"][k]}
    items=shared.rows("Item",["Name"],ids)
    assert all(v["name"]==items[v["itemId"]]["Name"] for r in book for k in ("items","optionalItems") for v in r["rewards"][k])
    return dict(registered=False,count=len(book),quests=book),manifest,{q:sorted(prior[q]) for q in sorted(set(named)&prior.keys())}
if __name__=="__main__":
    doc,m,e=build();print("named",len(m)+len(e),"new",len(m),"existing",len(e))
