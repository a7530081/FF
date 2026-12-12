"""Reconstruct class-dependent display rows from native TC data and replay R10 fixtures."""
import gzip
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[1]
sys.path[:0] = [str(WORK/"systems/solo-round2"),str(WORK/"sb-base/tools")]
from native import rows, SCHEMA
from routes import scan, EXD

DATA = SCHEMA.parents[3]/"modules/quest_execution/data"


def fields(sheet):
    schema = json.loads((SCHEMA/(sheet+".json")).read_bytes())["fields"]
    return [f["name"] for f in sorted(schema,key=lambda f:f["original_index"])]


def collect():
    qsheet = rows("Quest",["Name","Expansion","ItemRewardType",*[f"Reward[{i}]" for i in range(7)]])
    quests = {q:r for q,r in qsheet.items() if r["Name"] and r["ItemRewardType"]==6}
    assert all(r["Reward[0]"] and not any(r[f"Reward[{i}]"] for i in range(1,7)) for r in quests.values())
    links = {q:r["Reward[0]"] for q,r in quests.items()}
    names = fields("QuestClassJobReward")
    values = rows("QuestClassJobReward",names)
    r10 = json.loads((DATA/"reward_support_tables.json").read_bytes())
    sheet_hash = hashlib.sha256((EXD/"QuestClassJobReward.exh").read_bytes()).hexdigest()
    assert r10["sources"]["QuestClassJobReward"]["header_sha256"] == sheet_hash
    ref = {(r["row_id"],r["subrow_id"]):r["values"] for r in r10["tables"]["QuestClassJobReward"]}
    assert set(ref)==set(values) and all([row[n] for n in names]==ref[k] for k,row in values.items())
    cats = {r["ClassJobCategory"] for r in values.values()}
    jobs = {j:code for j,(code,) in scan("ClassJob",[1]) if code}
    assert sorted(jobs)==list(range(1,43))
    membership = rows("ClassJobCategory",list(jobs.values()),cats)
    members = {c:[j for j,n in jobs.items() if row[n]] for c,row in membership.items()}
    selected = {}
    all_items = set()
    for (parent,sub),r in values.items():
        if parent not in links.values():
            continue
        assert not any(r[name] for name in names[13:15]+names[19:21])
        item_slots = {}
        for key,id_field,quantity in (("items","RewardItem","RewardAmount"),("required","RequiredItem","RequiredAmount")):
            slots = []
            for i in range(4):
                item,n = r[f"{id_field}[{i}]"],r[f"{quantity}[{i}]"]
                assert bool(item)==bool(n)
                if item:
                    slots.append((i,item,n))
                    all_items.add(item)
            item_slots[key]=slots
        selected.setdefault(parent,[]).append(dict(id=sub,category=r["ClassJobCategory"],**item_slots))
    names_by_item = {k:v["Name"] for k,v in rows("Item",["Name"],all_items).items()}
    assert set(names_by_item)==all_items and all(names_by_item.values())
    return dict(quests=links,rows=selected,categories=members), names_by_item, sheet_hash, len(values), quests


def patch_for(data):
    text = (HERE/"rule.py").read_text(encoding="utf8").rstrip()
    # Keep one subrow per line in the generated patch.
    compact = lambda obj: json.dumps(obj,separators=(",",":"),sort_keys=True)
    groups = [f'{compact(str(parent))}:['+",\n".join(compact(row) for row in entries)+"]"
              for parent,entries in sorted(data["rows"].items())]
    document = '{"quests":'+compact(data["quests"])+',\n"categories":'+compact(data["categories"])+',\n"rows":{\n'+",\n".join(groups)+"\n}}"
    bodies = {"rule.py":text,"reward-rows.json":document}
    patch = HERE/"preview.patch"
    out = []
    for name,body in bodies.items():
        path="tools/quest-class-reward-preview/"+name
        lines=body.splitlines()
        out.extend([f"diff --git a/{path} b/{path}","new file mode 100644","--- /dev/null","+++ b/"+path,
                    f"@@ -0,0 +1,{len(lines)} @@",*["+"+s for s in lines]])
    patch.write_text("\n".join(out)+"\n",encoding="utf8",newline="\n")
    return patch


def verify():
    catalog, items, header_hash, nrows, quest_rows = collect()
    patch = patch_for(catalog)
    bindings = {}
    pairs = set()
    selected = required = 0
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        subprocess.run(["git","apply","--no-index",str(patch)],check=True,cwd=tmp,
                       env=dict(os.environ,GIT_CEILING_DIRECTORIES=str(HERE)))
        spec=importlib.util.spec_from_file_location("replayed_class_reward",Path(tmp)/"tools/quest-class-reward-preview/rule.py")
        module=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with gzip.open(DATA/"native_fixed_reward_cases.jsonl.gz","rt",encoding="utf8") as stream:
            for line,text in enumerate(stream,1):
                r=json.loads(text)
                if r.get("item_reward_type")!=6:
                    continue
                q,job=r["quest_id"],r["context"]["class_job_id"]
                assert q in catalog["quests"] and (q,job) not in pairs
                pairs.add((q,job))
                b=bindings.setdefault(q,dict(firstLine=line,lastLine=line,selected=0,withTurnIn=0))
                b["lastLine"]=line
                observed=module.preview(q,job,enabled=True)
                assert module.preview(q,job) is None
                if not 1<=job<=42:
                    assert observed is None and r["native_display_items"]==[]
                    continue
                portable=r["portable"]
                resolution=portable["resolution"]
                assert r["native_matches_portable"] and observed["row"]==resolution["row_id"]
                assert observed["subrow"]==resolution.get("subrow_id")
                assert [(i,n) for _,i,n in observed["items"]]==[(v["item_id"],v["count"]) for v in r["native_display_items"]]
                for key, refkey in (("items","items"),("required","required_items")):
                    assert observed[key]==[(v["slot"],v["item_id"],v["count"]) for v in portable[refkey]]
                if observed["subrow"] is not None:
                    selected+=1
                    b["selected"]+=1
                if observed["required"]:
                    required+=1
                    b["withTurnIn"]+=1
        assert pairs=={(q,j) for q in catalog["quests"] for j in range(46)}
        for job in (-1,True,None,7.0,43,46,1000):
            assert module.preview(67748,job,enabled=True) is None
        assert module.preview(70058,19,enabled=True) is None
        assert module.preview(67748,19,enabled=True)["items"]==[(0,13611,1),(1,13624,1)]
        assert module.preview(67748,20,enabled=True)["items"]==[(0,13612,1)]
        assert module.preview(67749,19,enabled=True)["required"]!=[]
    result = dict(source="Quest, QuestClassJobReward, ClassJob, ClassJobCategory, Item",
                  headerSHA256=header_hash,fullSubrowTable=nrows,quests=len(quest_rows),linkedRows=len(catalog["rows"]),
                  linkedSubrows=sum(map(len,catalog["rows"].values())),namedJobCases=len(quest_rows)*42,
                  referenceCases=len(pairs),selected=selected,withTurnIn=required,
                  items=items,bindings={q:dict(name=r["Name"],expansion=r["Expansion"],rewardRow=r["Reward[0]"],**bindings[q])
                                        for q,r in quest_rows.items()})
    (HERE/"verified.json").write_text(json.dumps(result,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    print({k:v for k,v in result.items() if k not in ("items","bindings")})


if __name__=="__main__":
    verify()

