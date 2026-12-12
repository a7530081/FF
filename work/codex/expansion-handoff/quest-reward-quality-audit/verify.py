"""Audit the proposal's 737 MSQ item rewards; no game, script or service execution."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import gzip
import importlib.util
import json
import sys

HERE = Path(__file__).resolve().parent
HAND = HERE.parent
WORK = HAND.parent
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("stage_links",HAND/"duty-stage-links/verify.py")
links = importlib.util.module_from_spec(spec)
spec.loader.exec_module(links)
u = links.u
tc = links.c.terms.rows
read = links.read
from audit import SCHEMAS, EXD
import _msq_schema as sheets

VERSIONS = {"hw":138,"sb":162,"shb":157,"ew":155,"dt":125}
FIXED = [(f"Reward[{s}]",f"ItemCountReward[{s}]",f"Unknown{s}",f"RewardStain[{s}]") for s in range(7)]
CHOICE = [(f"OptionalItemReward[{s}]",f"OptionalItemCountReward[{s}]",f"OptionalItemIsHQReward[{s}]",
           f"OptionalItemStainReward[{s}]") for s in range(5)]


def proposals():
    result = {}
    for ver,n in VERSIONS.items():
        route = {x["id"] for x in read(WORK/f"{ver}-base/routes/main.json")}
        assert len(route) == n
        for patch in sorted((WORK/f"{ver}-base").glob("*definitions*/*definitions.patch")):
            for q in links.added_json(patch)["quests"]:
                k = q["questId"]
                assert k in route and k not in result and not q["enabled"]
                result[k] = (ver,q)
        assert route <= result.keys()
    assert len(result) == sum(VERSIONS.values()) == 737
    return result


def source():
    # Independently resolve the pinned local schema to the actual TC EXH header.
    _,columns,_,_ = sheets.named_columns(EXD,"Quest",SCHEMAS["Quest"])
    pos = {name:(i,code,offset) for name,code,offset,i in columns}
    assert [pos[row[2]] for row in FIXED+CHOICE] == [(1466+i,1,2406+i) for i in range(7)] + [
        (1490+i,1,2413+i) for i in range(5)]
    assert pos["ItemRewardType"][0] == 1451
    for group,bases in ((FIXED,(1452,1459,1466,1473)),(CHOICE,(1480,1485,1490,1495))):
        for i,fields in enumerate(group):
            assert tuple(pos[col][0] for col in fields) == tuple(n+i for n in bases)
    wanted = {f for slot in FIXED+CHOICE for f in slot} | {"Name","ItemRewardType"}
    raw = u.native("Quest",None,wanted)
    direct = {k:r for k,r in raw.items() if r["Name"] and r["ItemRewardType"]==1}
    return direct,dict(schema=SCHEMAS["Quest"].name,questExh=sha256((EXD/"Quest.exh").read_bytes()).hexdigest(),
                       itemExh=sha256((EXD/"Item.exh").read_bytes()).hexdigest(),
                       flagColumns={row[2]:pos[row[2]] for row in FIXED+CHOICE})


def contrast(direct,items):
    # Native TC has only "Unknown" here. An external display projection is not a payout contract.
    evidence = []
    matched = set()
    r10 = links.c.branch.ROUTES.parent
    with gzip.open(r10/"native_fixed_reward_cases.jsonl.gz","rt",encoding="utf8") as f:
        for ln,s in enumerate(f,1):
            ref = json.loads(s)
            if ref["kind"] != "fixed_reward_switch":
                continue
            k = ref["quest_id"]
            if k not in direct:
                continue
            assert k not in matched and ref["item_reward_type"] == 1
            matched.add(k)
            tcrow = direct[k]
            seen = [(i,tcrow[a],tcrow[b],tcrow[c],tcrow[d]) for i,(a,b,c,d) in enumerate(FIXED)
                    if tcrow[a] and tcrow[b] > 0]
            display = ref["native_display_items"]
            assert len(seen) == len(display)
            for (slot,item,qty,bit,stain),row in zip(seen,display):
                assert (item,qty,stain) == (row["item_id"],row["count"],row["stain"])
                assert type(bit) is bool and bit == row["hq"]
                if bit or (k==69952 and item==36060):
                    assert items[item]["CanBeHq"]
                    evidence.append(dict(quest=k,slot=slot,item=item,count=qty,field=FIXED[slot][2],
                                         raw=bit,displayHQ=row["hq"],r10Line=ln))
    assert matched == set(direct)
    flagged = [x for x in evidence if x["raw"]]
    assert len(flagged)==13 and len({x["quest"] for x in flagged})==11
    assert {x["slot"] for x in flagged} == {0,1,2}
    assert {(x["quest"],x["raw"]) for x in evidence if x["item"]==36060} == {(69952,False),(70252,True)}
    with gzip.open(r10/"native_reward_selection_cases.jsonl.gz","rt",encoding="utf8") as f:
        fixtures = [v for s in f if (v:=json.loads(s)).get("family") == "fixed" and
                    v["kind"]=="original_reward_row_projection_block"]
    assert len(fixtures)==4 and all(v["raw_field_source_quest"]==65886 for v in fixtures)
    assert sum(v["hq_fixture"] for v in fixtures)==2
    assert all(v["hq_fixture"] == v["counterfactual_HQ_override"] for v in fixtures)
    return dict(namedDirect=len(matched),positiveSlots=len(flagged),contrast=evidence,excludedOverrides=2,
                fixedQualitySemantics="OPEN")


def examine(k,ver,q,raw,items):
    rw = q["rewards"]
    assert raw["Name"] == q["name"] and raw["ItemRewardType"] == 1
    result = dict(id=k,version=ver,type=1,definitionHash=links.digest(q),items=[],optionalItems=[],issues=[])
    for kind,cols in (("items",FIXED),("optionalItems",CHOICE)):
        choice = kind=="optionalItems"
        rows = result[kind]
        for i,(a,b,c,d) in enumerate(cols):
            item,count,flag,stain = (raw[key] for key in (a,b,c,d))
            assert type(flag) is bool
            if not item:
                if count or flag or stain:
                    result["issues"].append(dict(reason="empty-with-metadata",kind=kind,slot=i,count=count,
                                                 flag=flag,stain=stain))
                continue
            it = items[item]
            data = rw[kind][len(rows)]
            assert i == len(rows) and it["Name"] and type(data["count"]) is int
            assert (item,it["Name"],count) == (data["itemId"],data["name"],data["count"])
            assert stain == 0 and data.get("stain",0) == stain
            if count <= 0:
                result["issues"].append(dict(reason="zero-count",kind=kind,slot=i,item=item,count=count))
            if choice:
                assert data["hq"] is flag and (not flag or it["CanBeHq"])
                hq = flag
            else:
                assert "hq" not in data and data["stain"] == stain
                # "Cannot be HQ" establishes normal quality independently of the unknown flag.
                hq = None if it["CanBeHq"] else False
                if hq is None or flag:
                    result["issues"].append(dict(reason="fixed-quality-unproven",kind=kind,slot=i,item=item,
                                                 field=c,raw=flag))
            rows.append(dict(slot=i,item=item,count=count,hq=hq,stain=stain,canHq=it["CanBeHq"],
                             dyeCount=it["DyeCount"],field=c,raw=flag))
        assert len(rw[kind]) == len(rows)
    result["status"] = "OPEN" if result["issues"] else "items" if result["items"] or result["optionalItems"] else "none"
    return result


def counts(group):
    good = [r for r in group if r["status"]!="OPEN"]
    return dict(total=len(group),open=len(group)-len(good),eligible=len(good),
                noItems=sum(r["status"]=="none" for r in good),
                fixedQuests=sum(bool(r["items"]) for r in good),fixedSlots=sum(len(r["items"]) for r in good),
                choiceQuests=sum(bool(r["optionalItems"]) for r in good),
                choiceSlots=sum(len(r["optionalItems"]) for r in good),
                hqQuests=sum(any(s["hq"] for s in r["optionalItems"]) for r in good),
                hqSlots=sum(s["hq"] for r in good for s in r["optionalItems"]))


def main():
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    defs = proposals()
    direct,meta = source()
    assert defs.keys() <= direct.keys()
    ids = {direct[k][s[0]] for k in defs for s in FIXED+CHOICE} - {0}
    ids |= {r[a] for r in direct.values() for a,b,c,d in FIXED if r[c] and r[a] and r[b]>0}
    items = tc("Item",["Name","CanBeHq","DyeCount"],ids)
    check = u.native("Item",ids,{"Column9","Column27","Column28"})
    assert set(items)==set(check)==ids
    for k,v in items.items():
        assert (v["Name"],v["CanBeHq"],v["DyeCount"]) == tuple(check[k][f"Column{i}"] for i in (9,27,28))
    evidence = contrast(direct,items)
    audit = [examine(k,*defs[k],direct[k],items) for k in sorted(defs)]
    rows = [r for r in audit if r["status"]!="OPEN"]
    unresolved = [r for r in audit if r["status"]=="OPEN"]
    assert all(s["raw"] is False for r in audit for s in r["items"])
    hazards = Counter(issue["reason"] for r in unresolved for issue in r["issues"])
    assert hazards=={"empty-with-metadata":3,"zero-count":1,"fixed-quality-unproven":21}
    assert {r["id"] for r in unresolved if any(s["reason"]!="fixed-quality-unproven" for s in r["issues"])} == {
        68612,68838,69601,70493}
    summary = counts(audit)
    assert list(summary.values()) == [737,24,713,364,133,156,225,969,122,432]
    assert sum(len(r["items"]) for r in audit)==178 and sum(len(r["optionalItems"]) for r in audit)==983
    assert sum(s["hq"] for r in audit for s in r["optionalItems"])==441
    # Reuse the existing 46 results without running its service or changing its files.
    prior = {r["id"]:r for r in read(HAND/"duty-reward-quality/verified.json")["rows"]}
    assert len(prior)==46 and prior.keys() <= {r["id"] for r in rows}
    for r in rows:
        if r["id"] in prior:
            for kind in ("items","optionalItems"):
                assert prior[r["id"]][kind] == [{k:s[k] for k in ("item","count","hq")} for s in r[kind]]
    out = dict(counts=summary,versions={v:counts([r for r in audit if r["version"]==v]) for v in VERSIONS},
               issues=hazards,source=meta,controls=evidence,priorMatched=len(prior),live=False,registered=False,
               rows=rows,open=unresolved)
    (HERE/"verified.json").write_bytes((json.dumps(out,ensure_ascii=False,separators=(",",":"))+"\n").encode("utf8"))
    print(summary,hazards,evidence["namedDirect"],evidence["positiveSlots"],len(prior))


if __name__=="__main__":
    main()
