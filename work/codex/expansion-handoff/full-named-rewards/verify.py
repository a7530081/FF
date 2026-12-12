"""Compile the unified book from local data, then replay the single host entry in isolation."""
import gzip
import json
import sys
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

sys.dont_write_bytecode=True
from audit import collect, each, rows, HERE, SCHEMA
from entry import open_catalog, Context


def additional_names(catalog):
    ids={21080}
    for case in each("native_fixed_reward_cases.jsonl.gz"):
        if case["kind"]!="fixed_reward_switch" or case["item_reward_type"]!=6 or case["quest_id"] not in catalog:continue
        for v in case["native_display_items"]+case["portable"]["required_items"]:
            ids.add(v["item_id"])
    info=rows("Item",["Name"],ids)
    assert set(info)==ids and all(v["Name"] for v in info.values())
    return {i:v["Name"] for i,v in info.items()}


def compact(row):
    return dict(item_id=row["itemId"],count=row["count"],hq=row["hq"],stain=row["stain"])


def replay(book):
    native_cases=Counter()
    rejected=Counter()
    option_slots=0
    for q,r in book.rows.items():
        ctx=Context("a",q)
        assert book.preview("a",q,ctx) is None
        assert book.preview("other",q,ctx,enabled=True) is None
        assert book.preview("a",q,Context("a",q+1),enabled=True) is None
        out=book.preview("a",q,ctx,enabled=True)
        assert out["selected"] is None and out["optional"]==r["optional"] and out["open"]==r["open"]
        for item in r["optional"]:
            picked=book.preview("a",q,ctx,enabled=True,selected_slot=item["slot"])
            assert picked["selected"]==item and picked["optional"]==out["optional"]
            option_slots+=1
        for bad in (False,-1,5):
            try:book.preview("a",q,ctx,enabled=True,selected_slot=bad)
            except ValueError:pass
            else:raise AssertionError((q,bad))
        for issue in r["open"]:
            if issue["kind"]=="optional":
                try:book.preview("a",q,ctx,enabled=True,selected_slot=issue["slot"])
                except ValueError:pass
                else:raise AssertionError("unknown optional slot was accepted")
        if r["type"]!=1:
            assert out["status"].startswith("OPEN")
        if out["optional"]:
            out["optional"][0]["count"]=-1
            assert r["optional"][0]["count"]>0
    for case in each("native_fixed_reward_cases.jsonl.gz"):
        q=case.get("quest_id")
        if case["kind"]!="fixed_reward_switch" or q not in book.rows:continue
        c=case["context"]
        t=case["item_reward_type"]
        ctx=Context("a",q,c["sex"],c["quest_work_flags"],c["class_job_id"],8,c["beast_ranks"].get("8"))
        out=book.preview("a",q,ctx,enabled=True)
        if t==6 and not 1<=ctx.job<=42:
            assert out["status"]=="OPEN-job" and not out["fixed"]
            rejected[t]+=1
            continue
        expected=case["native_display_items"]
        if t==1:
            withheld={v["raw"][0] for v in out["open"] if v["kind"]=="fixed" and v["reason"]=="missing-item"}
            expected=[v for v in expected if v["item_id"] not in withheld]
        assert [compact(v) for v in out["fixed"]]==expected,(q,t,out,case)
        if t==6:
            assert [(v["itemId"],v["count"]) for v in out["required"]]==[(v["item_id"],v["count"]) for v in case["portable"]["required_items"]]
        assert out==book.preview("a",q,ctx,enabled=True)
        native_cases[t]+=1
    direct_options=0
    for case in each("native_reward_selection_cases.jsonl.gz"):
        if (case["kind"]!="original_reward_row_projection_block" or case["counterfactual_HQ_override"]
                or case["family"]!="optional"):continue
        q=case["raw_field_source_quest"]
        item=book.preview("a",q,Context("a",q),enabled=True,selected_slot=case["slot"])["selected"]
        assert [item[k] for k in ("itemId","count","stain","hq")]==[case[k] for k in ("original_item_id","count","stain","hq_fixture")]
        direct_options+=1
    return dict(supportedNativeCases=native_cases,unsupportedContexts=rejected,allValidOptionalSelections=option_slots,
                directOriginalOptionCases=direct_options,invalidOptionTests=len(book.rows)*3)


def main():
    catalog,stats=collect()
    data=dict(quests=catalog,additionalNames=additional_names(catalog))
    ids=set(data["additionalNames"]) | {r["itemId"] for q in catalog.values() for k in ("fixed","optional") for r in q[k]}
    ids.update(v["raw"][0] for q in catalog.values() for v in q["open"] if v["raw"][0])
    cond=json.loads((HERE.parent/"conditional-item-preview/catalog.json").read_bytes())
    ids.update(r["item_id"] for q in cond.values() for r in q["slots"])
    tc={i:r["Name"] for i,r in rows("Item",["Name"],ids).items()}
    schema=json.loads((SCHEMA/"Item.json").read_bytes())
    col=next(f["original_index"] for f in schema["fields"] if f["name"]=="Name")
    names={}
    with gzip.open(SCHEMA.parent/schema["data_file"],"rt",encoding="utf8") as stream:
        for line in stream:
            r=json.loads(line)
            if r["row_id"] in ids:names[r["row_id"]]=r["values"][col]
    assert names==tc
    stats["r10AndNativeItemNameRows"]=len(names)
    stats["absentItemIds"]=sorted(ids-set(tc))
    stats["emptyNames"]=sorted(i for i,n in tc.items() if not n)
    path=HERE/"catalog.json"
    with TemporaryDirectory(dir=HERE) as td:
        temp=Path(td)/"catalog.json"
        with temp.open("w",encoding="utf8",newline="\n") as f:
            f.write('{"additionalNames":'+json.dumps(data["additionalNames"],ensure_ascii=False,separators=(",",":"))+',"quests":{\n')
            for i,(q,r) in enumerate(sorted(catalog.items())):
                f.write((',' if i else '')+json.dumps(str(q))+':'+json.dumps(r,ensure_ascii=False,separators=(",",":"))+'\n')
            f.write('}}\n')
        with open_catalog(temp) as book:
            stats.update(replay(book))
        temp.replace(path)
    stats["slots"]={k:dict(hq=sum(v["hq"] for r in catalog.values() for v in r[k]),
                           stained=sum(bool(v["stain"]) for r in catalog.values() for v in r[k])) for k in ("fixed","optional")}
    (HERE/"verified.json").write_text(json.dumps(stats,indent=1,ensure_ascii=False)+"\n","utf8")
    print(stats)

if __name__=="__main__":main()

