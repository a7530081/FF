"""Inspect compiled default-off plans in one independent service build."""
from pathlib import Path
from collections import Counter
import sys,re,hashlib,json
HERE=Path(__file__).resolve().parent
HAND=HERE.parent
WORK=HAND.parent
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,driver,read
BASE="389ce32"
suites=["hw-base/trade-routes","sb-base/trade-routes","shb-base/trade-routes","ew-base/trade-routes","dt-base/trade-routes","dt-base/70476-delivery","dt-base/70835-transfer","ew-base/69932-transfer","hw-base/encounter-routes","sb-base/encounter-routes","shb-base/encounter-routes","shb-base/68834-watch","shb-base/68845-event-item","shb-base/69153-supply","ew-base/encounter-routes","ew-base/70208-four-sites","ew-base/69929-field-item","dt-base/encounter-routes","hw-base/patrol-search","sb-base/67989-receipt","sb-base/68030-receipt","sb-base/68017-amount","sb-base/double-patrol","sb-base/68040-trade","shb-base/68819-sites","shb-base/69149-ranges","shb-base/69171-encounters","shb-base/68865-supplies","shb-base/68830-branch","ew-base/70211-bindings","dt-base/70783-bindings","dt-base/70909-bindings"]
def run():
    rows=read(HAND/"transfer-coverage/verified.json")["rows"]
    lookup={x["id"]:x for x in rows}
    assert len(lookup)==len(rows)==737
    common=read(HAND/"direct-start/verified.json")["patches"]
    stack=common[:]
    inputs={}
    evidence={}
    for folder in suites:
        v=read(WORK/folder/"verified.json")
        assert v["patches"][:-1]==common and v["live"] is False and v["registered"] is False and v["synthetic"] is True
        assert v["result"].get("routes",1)==len(v["plans"]) and v["result"]["paid"]>=len(v["plans"])
        patch=v["patches"][-1]
        assert patch.startswith(folder+"/") and patch not in stack
        stack.append(patch)
        raw=(WORK/patch).read_bytes().replace(b"\r\n",b"\n")
        name,=re.findall(r"private static \w+\? (\w+)\(int n\)",raw.decode())
        assert name not in inputs
        inputs[name]=v["plans"]
        evidence[name]=dict(folder=folder,base=v["base"],sha256=hashlib.sha256(raw).hexdigest(),offline=v["result"],open=v["open"])
        for p in v["plans"]:
            row=lookup[p["Id"]]
            assert row["status"]==("pending" if p["Id"] in (70211,70783,70909) else "queued") and not row["live"]
            row.update(status="paid",reference=folder,gap=None)
            p.pop("Line")
            p.pop("Sha")
            for step in p["Steps"]:step.pop("Calls")
    # Record superseding evidence separately. No change to the original binding gate.
    binding=read(WORK/"dt-base/70467-bindings/verified.json")
    assert binding["matched"]==8 and not binding["differences"]
    lookup[70467]["additionalEvidence"]="dt-base/70467-bindings"
    counts=dict(Counter(r["status"] for r in rows))
    assert counts==dict(full=46,end=5,open=11,paid=288,pending=24,queued=363)
    def setup(tree):
        scope.BASE=scope.full.BASE=BASE
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for plans in inputs.values():
            for p in plans:
                q=book[p["Id"]]
                assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted({s["Stage"] for s in p["Steps"]})
        (tree/"routes.json").write_text(json.dumps(inputs),encoding="utf8")
    result=driver.replay(HERE,BASE,[WORK/f for f in stack],setup,b.module(HAND/"contact-settlement").extra())
    n=sum(map(len,inputs.values()))
    assert result==dict(matched=n,rejected=(n+1)*len(inputs)-n,suites=len(inputs))
    (HERE/"apply-order.md").write_text("# 五版補充層套用順序\n\n僅供獨立副本。所有入口保持關閉，順序按此次合驗。基準 "+BASE+"。\n\n"+
        "\n".join(f"{i}. [{f}](../../{f})" for i,f in enumerate(stack,1))+"\n",encoding="utf8",newline="\n")
    for era in ("hw","sb","shb","ew","dt"):
        out=[r for r in rows if r["era"]==era]
        (HERE/(era+"-quest-status.json")).write_text(json.dumps(out,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    record=dict(base=BASE,live=False,registered=False,counts=counts,patches=stack,results=result,suites=evidence)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result,counts)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
