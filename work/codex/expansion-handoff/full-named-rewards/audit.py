"""Reconcile named TC Quest reward slots with R10's data-only raw and display records."""
import gzip
import json
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

HERE=Path(__file__).resolve().parent
HAND=HERE.parent
ROOT=HERE.parents[3]
sys.path.insert(0,str(ROOT/"work/codex/systems/solo-round2"))
from native import rows, SCHEMA

R10=SCHEMA.parents[3]/"modules/quest_execution/data"
FIXED=[(f"Reward[{i}]",f"ItemCountReward[{i}]",f"Unknown{i}",f"RewardStain[{i}]") for i in range(7)]
OPTIONAL=[(f"OptionalItemReward[{i}]",f"OptionalItemCountReward[{i}]",f"OptionalItemIsHQReward[{i}]",f"OptionalItemStainReward[{i}]") for i in range(5)]


def each(name):
    with gzip.open(R10/name,"rt",encoding="utf8") as stream:
        for line in stream:
            yield json.loads(line)


def collect():
    native={q:r for q,r in rows("Quest",["Name","ItemRewardType"]+[f for group in FIXED+OPTIONAL for f in group]).items() if r["Name"]}
    # Indirect values in fixed slots for kinds 6/7 are not Item keys.
    ids={r[s[0]] for r in native.values() for s in OPTIONAL+(FIXED if r["ItemRewardType"] in (1,3,5) else [])}-{0}
    info=rows("Item",["Name","CanBeHq","DyeCount"],ids)
    stains={r[s[3]] for r in native.values() for s in FIXED+OPTIONAL}-{0}
    stain_rows=rows("Stain",["Name"],stains)
    catalog={}
    raw_slots=Counter()
    warnings=Counter()
    missing_metadata=[]
    for rec in each("quest_runtime_catalog.jsonl.gz"):
        q=rec["quest_id"]
        if q not in native:
            continue
        assert q not in catalog
        r=native[q]
        typ=r["ItemRewardType"]
        assert typ==rec["rewards"]["item_reward_type"]
        reference={v["raw_column"]:v["value"] for v in rec["raw_reward_fields"]}
        entry=dict(name=r["Name"],type=typ,fixed=[],optional=[],open=[])
        for kind,columns,bases in (("fixed",FIXED,(1452,1459,1466,1473)),("optional",OPTIONAL,(1480,1485,1490,1495))):
            reported=[]
            for i,fields in enumerate(columns):
                item,count,hq,stain=[r[f] for f in fields]
                coords=[c+i for c in bases]
                assert [reference[c] for c in coords]==[item,count,hq,stain], (q,kind,i)
                if not item and not any((count,hq,stain)):
                    continue
                if kind=="fixed" and typ not in (1,3,5):
                    continue
                source=dict(slot=i,item_id=item,count=count,hq=bool(hq),stain=stain,source_columns=coords)
                if item:
                    reported.append(source)
                if kind=="fixed" and typ in (3,5):
                    # Selection is owned by the specialized package. Preserve raw slot anomalies here too.
                    if not item:
                        entry["open"].append(dict(kind=kind,slot=i,reason="empty-with-metadata",raw=[item,count,hq,stain]))
                        warnings[kind,"empty-with-metadata"]+=1
                    continue
                meta=info.get(item,{})
                reason=None
                if not item:reason="empty-with-metadata"
                elif count<=0:reason="zero-count"
                elif not meta.get("Name"):reason="missing-item"
                elif hq and not meta["CanBeHq"]:reason="incompatible-HQ"
                elif stain and (not meta["DyeCount"] or stain not in stain_rows):reason="incompatible-stain"
                if reason:
                    entry["open"].append(dict(kind=kind,slot=i,reason=reason,raw=[item,count,hq,stain]))
                    warnings[kind,reason]+=1
                    if item:missing_metadata.append((q,kind,i))
                    continue
                entry[kind].append(dict(slot=i,itemId=item,name=meta["Name"],count=count,hq=bool(hq),stain=stain))
                raw_slots[kind]+=1
            if kind=="optional" or typ in (1,3,5):
                assert reported==rec["rewards"][kind+"_items"],(q,kind,reported,rec["rewards"][kind+"_items"])
        catalog[q]=entry
    assert set(catalog)==set(native)
    fixed_cases=0
    seen=set()
    for sample in each("native_fixed_reward_cases.jsonl.gz"):
        if sample["kind"]!="fixed_reward_switch":continue
        q=sample["quest_id"]
        if q not in native or native[q]["ItemRewardType"]!=1:continue
        assert q not in seen and sample["item_reward_type"]==1
        seen.add(q)
        r=native[q]
        display=[dict(item_id=r[a],count=r[b],hq=bool(r[c]),stain=r[d]) for a,b,c,d in FIXED if r[a] and r[b]>0]
        if sample["native_display_items"]!=display:
            raise ValueError((q,display,sample["native_display_items"]))
        assert sample["native_matches_portable"] is True
        fixed_cases+=1
    assert seen=={q for q,r in native.items() if r["ItemRewardType"]==1}
    old=json.loads((HAND/"quest-reward-items/quotes.json").read_bytes())
    for k,entry in old.items():
        new=catalog[int(k)]
        assert new["type"]==entry["type"]==1
        if not entry["open"]:
            assert new["fixed"]==entry["fixed"] and new["optional"]==entry["optional"] and not new["open"]
    return catalog,dict(named=len(catalog),types=Counter(r["type"] for r in catalog.values()),prior=len(old),
                        new=len(catalog)-len(old),slotCounts=raw_slots,type1Displays=fixed_cases,
                        anomalies={f"{a}/{b}":n for (a,b),n in sorted(warnings.items())},
                        issuesWithNonzeroItem=len(missing_metadata),r10CatalogHash=sha256((R10/"quest_runtime_catalog.jsonl.gz").read_bytes()).hexdigest())


if __name__=="__main__":
    _,report=collect()
    print(report)

