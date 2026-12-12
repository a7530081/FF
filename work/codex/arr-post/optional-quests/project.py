"""Expand only named native Expansion=0 rows missing from formal prior proposals."""
from collections import Counter
from pathlib import Path
import importlib.util,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
ROOT=WORK.parents[1]
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
shared=load("arr_optional_shared",WORK/"hw-base/optional-quests/project.py")
read=shared.read

def build():
    versions={q:(name,version) for q,(name,version) in shared.scan("Quest",[0,2])}
    named={q for q,(name,ex) in versions.items() if name and ex==0}
    arr={row["id"] for row in read(WORK/"arr-base/quest-status.json")}
    catalogs=shared.existing()
    for r in read(WORK/"expansion-handoff/arr-catalog-521/additions.json")["quests"]:
        catalogs[r["questId"]].add("expansion-handoff/arr-catalog-521/additions.json")
    assert len(arr)==521 and arr<=catalogs.keys()
    bookids=named-catalogs.keys()
    others={}
    for tag,version in [("hw",1),("sb",2),("shb",3),("ew",4),("dt",5)]:
        # Independently verify cross-edition isolation even before an optional book is published.
        inventory=WORK/f"{tag}-base/optional-quests/inventory.json"
        other_named={q for q,(name,e) in versions.items() if name and e==version}
        assert named.isdisjoint(other_named)
        if inventory.exists():
            ids={int(id) for id in read(inventory)["new"]}
            assert ids<=other_named and ids.isdisjoint(bookids)
            others[tag]=len(ids)
        else:others[tag]=None
    native=shared.rows("Quest",shared.fields()+["JournalGenre"],bookids)
    genres={k:[v["Name"]] for k,v in shared.rows("JournalGenre",["Name"],{r["JournalGenre"] for r in native.values()}).items()}
    document=[];manifest={}
    for id in sorted(bookids):
        raw=read(ROOT/f"data/story/quests/quests/{id}.json")
        try:q=shared.check_and_project(id,raw,native[id])
        except Exception as e:raise ValueError(f"failed quest {id}") from e
        group=native[id]["JournalGenre"]
        assert group==raw["journal"]["genreId"] and genres[group][0]==(raw["journal"]["genre"] or ""), (id,group,genres[group],raw["journal"])
        q["nativeJournalGenre"]=dict(id=group,name=genres[group][0])
        document.append(q)
        manifest[id]=dict(name=q["name"],genre=group,genreName=genres[group][0],steps=len(q["steps"]),nativeRewardType=q["nativeItemRewardType"],
                          unresolved=sum(s["type"]=="unresolved" for s in q["steps"]),open=q["openReasons"])
    item_ids={i["itemId"] for r in document for k in ("items","optionalItems") for i in r["rewards"][k]}
    item_names=shared.rows("Item",["Name"],item_ids)
    for r in document:
        for k in ("items","optionalItems"):
            assert all(i["name"]==item_names[i["itemId"]]["Name"] for i in r["rewards"][k])
    excluded={q:sorted(catalogs[q]) for q in sorted(named&catalogs.keys())}
    meta=dict(scope=len(named),old521Within=len(named&arr),old521Outside={i:versions[i] for i in sorted(arr-named)},otherPrior=sorted(excluded.keys()-arr),
              otherOptionalBooks=others,unregistered=True)
    return dict(registered=False,count=len(document),quests=document),manifest,excluded,meta
if __name__=="__main__":
    doc,new,prior,meta=build();print(len(new),len(prior),meta)
