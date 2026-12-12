"""Audit native named quests, rebuild a disabled quote catalog, and replay every recorded context."""
from collections import Counter, defaultdict
from dataclasses import replace
from hashlib import sha256
import argparse
import gzip
import json
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
sys.path.insert(0,str(ROOT/"work/codex/systems/solo-round2"))
from native import rows, SCHEMA
from preview import Context, preview, load_catalog


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1)+"\n", encoding="utf8")


def audit():
    fixed = [(f"Reward[{i}]",f"ItemCountReward[{i}]",f"Unknown{i}",f"RewardStain[{i}]") for i in range(7)]
    scope = {q:v for q,v in rows("Quest",["Name","ItemRewardType","Expansion"]).items() if v["Name"]}
    selected = {q for q,v in scope.items() if v["ItemRewardType"] in (3,5)}
    native = rows("Quest",[f for slot in fixed for f in slot],selected)
    ids = {n[cols[0]] for n in native.values() for cols in fixed} - {0}
    items = rows("Item",["Name","CanBeHq","DyeCount"],ids)
    assert items.keys()==ids and all(v["Name"] for v in items.values())
    source = SCHEMA.parents[3]/"modules/quest_execution/data/native_fixed_reward_cases.jsonl.gz"
    cases = defaultdict(list)
    source_types = {}
    with gzip.open(source,"rt",encoding="utf8") as f:
        for line in f:
            case = json.loads(line)
            if case["kind"] != "fixed_reward_switch":
                continue
            q = case["quest_id"]
            typ = case["item_reward_type"]
            if q in scope:
                assert scope[q]["ItemRewardType"]==typ
                source_types[q] = typ
            if q in selected:
                cases[q].append(case)
    assert set(cases)==selected
    catalog={}
    for q,n in sorted(native.items()):
        row=scope[q]
        slots=[]
        empty=[]
        for i,cols in enumerate(fixed):
            item,count,hq,stain=(n[c] for c in cols)
            if not item:
                if any((count,hq,stain)):
                    empty.append(dict(slot=i,count=count,hq=bool(hq),stain=stain))
                continue
            assert count>0 and (not hq or items[item]["CanBeHq"]) and stain==0
            slots.append(dict(slot=i,item_id=item,name=items[item]["Name"],count=count,hq=bool(hq),stain=stain))
        expected_slots = [0,1] if row["ItemRewardType"]==3 else list(range(len(slots)))
        assert [v["slot"] for v in slots] == expected_slots
        assert len(slots)<=4
        catalog[q] = dict(name=row["Name"],type=row["ItemRewardType"],expansion=row["Expansion"],slots=slots,emptySlotMetadata=empty)
    counts=Counter(v["ItemRewardType"] for v in scope.values())
    return catalog,cases,dict(nativeNamed=len(scope),nativeTypes=counts,namedWithR10Switch=len(source_types),
                              namedMissingR10ByType=Counter(scope[q]["ItemRewardType"] for q in scope.keys()-source_types.keys()),
                              r10Sha256=sha256(source.read_bytes()).hexdigest(),uniqueItems=len(ids))


def replay(catalog,cases):
    counts=Counter()
    status=Counter()
    for q,row in catalog.items():
        typ=row["type"]
        selectors=set()
        for case in cases[q]:
            ctx=case["context"]
            profile=Context("source",q,ctx["sex"],ctx["quest_work_flags"])
            selector=ctx["sex"] if typ==3 else ctx["quest_work_flags"]
            assert selector not in selectors
            selectors.add(selector)
            assert preview(catalog,"source",q,profile) is None
            for char,quest,other in [("other",q,profile),("source",q+10000,profile),("source",q,replace(profile,quest=True))]:
                assert preview(catalog,char,quest,other,enabled=True) is None
            result=preview(catalog,"source",q,profile,enabled=True)
            visible=[{k:v[k] for k in ("item_id","count","hq","stain")} for v in result["display"]]
            assert visible==case["native_display_items"] and case["native_matches_portable"] is True
            expected_index=case["portable"]["resolution"]["index" if typ==3 else "selected_index"]
            idx=ctx["sex"] if typ==3 else result["contextSlot"]
            assert idx==expected_index
            compact=[{k:v[k] for k in ("slot","item_id","count","hq","stain")} for v in row["slots"] if v["slot"]==idx]
            portable=[{k:v[k] for k in ("slot","item_id","count","hq","stain")} for v in case["portable"]["items"]]
            assert compact==portable
            assert result==preview(catalog,"source",q,profile,enabled=True)
            counts[typ]+=1
            status[result["status"]]+=1
        assert selectors==(set(range(2)) if typ==3 else {0,2,4,6})
        for invalid in (None,-1,8,True,"0"):
            ctx=Context("source",q,invalid if typ==3 else None,invalid if typ==5 else None)
            result=preview(catalog,"source",q,ctx,enabled=True)
            assert result["status"]==("OPEN-profile" if typ==3 else "OPEN-index") and result["contextSlot"] is None
            assert len(result["display"])==(0 if typ==3 else len(row["slots"]))
        # Exposed preview data must never change the authoritative quote catalog.
        p=Context("source",q,0,0)
        quoted=preview(catalog,"source",q,p,enabled=True)
        quoted["display"][0]["count"]=-99
        assert row["slots"][0]["count"]>0
    assert preview(catalog,"source",-1,Context("source",-1),enabled=True) is None
    assert preview({1:{"type":6,"slots":[]}},"source",1,Context("source",1),enabled=True) is None
    return dict(casesByType=counts,displayResults=status,openSelectorTests=5*len(catalog))


def main(static):
    catalog,cases,report = audit()
    print(report,flush=True)
    if static:
        return
    write(HERE/'catalog.json',catalog)
    rebuilt = load_catalog(HERE/'catalog.json')
    assert rebuilt==catalog
    checked=replay(rebuilt,cases)
    report.update(checked)
    report["sourceBase"]=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    write(HERE/"verified.json",report)
    print(checked)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--static",action="store_true")
    main(parser.parse_args().static)

