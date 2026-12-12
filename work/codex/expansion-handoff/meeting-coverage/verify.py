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
BASE="68e145e"
FOLDERS=["shb-base/69172-receipt","shb-base/69174-receipt","ew-base/69996-flags","ew-base/70070-flags","ew-base/69971-sync","ew-base/69987-effects","hw-base/command-room","hw-base/67532-inquiry","hw-base/meetings","hw-base/67201-travel","sb-base/68172-grant","shb-base/69185-look"]
PENDING={69996:"active-location",69971:"success-target",69987:"effects",67201:"travel",69185:["slot-2-or-3","5010000-identity","stage-4-transition"]}
PROMOTED={69172:"quiz",69174:"battle",70070:"object-report",68172:"quantity"}
NEW={67139,67169,67181,67693,67697,67532}
def isolate(patch,quest):
    lines=(WORK/patch).read_text(encoding="utf8").splitlines(True)
    assert lines[1].startswith("new file") and lines[4].startswith("@@ -0,0 +1,")
    ids=set()
    body=[]
    for line in lines[5:]:
        m=re.match(r"^\+\s*(\d+)\s*=>\s*new\(",line)
        if m:
            ids.add(int(m[1]))
            if int(m[1])!=quest:continue
        body.append(line)
    assert quest in ids
    assert len(lines)-5-len(body)==len(ids)-1
    lines[4]="@@ -0,0 +1,"+str(len(body))+" @@\n"
    out=HERE/f"only-{quest}.patch"
    out.write_text("".join(lines[:5]+body),encoding="utf8",newline="\n")
    return out.relative_to(WORK).as_posix()
def run():
    old=HAND/"receipt-coverage"
    previous=read(old/"verified.json")
    rows=sum([read(old/(era+"-quest-status.json")) for era in ("hw","sb","shb","ew","dt")],[])
    lookup={row["id"]:row for row in rows}
    assert len(lookup)==len(rows)==737 and Counter(r["status"] for r in rows)==previous["counts"]
    common=read(HAND/"direct-start/verified.json")["patches"]
    stack=previous["patches"][:]
    inputs={};evidence={};ids=set()
    prior={v["folder"]:v["sha256"] for v in previous["suites"].values()}
    for folder in list(prior)+FOLDERS:
        v=read(WORK/folder/"verified.json")
        assert v["live"] is False and v["registered"] is False and v["synthetic"] is True
        assert v["result"]["paid"]>=len(v["plans"])
        assert v["patches"][:len(common)]==common
        tail=v["patches"][len(common):]
        if len(tail)>1:
            id0,=[p["Id"] for p in v["plans"]]
            assert len(tail)==2
            tail[0]=isolate(tail[0],id0)
        if folder not in prior:stack.extend(tail)
        patch=tail[0]
        assert stack.count(patch)==1
        raw=(WORK/patch).read_bytes().replace(b"\r\n",b"\n")
        digest=hashlib.sha256(raw).hexdigest()
        if folder in prior:assert digest==prior[folder]
        name,=re.findall(r"private static \w+\? (\w+)\(int n\)",raw.decode())
        assert name not in inputs
        inputs[name]=v["plans"]
        evidence[name]=dict(folder=folder,base=v["base"],sha256=digest,offline=v["result"],open=v["open"])
        for p in v["plans"]:
            n=p["Id"]
            assert n not in ids and lookup[n]["live"] is False
            ids.add(n)
            row=lookup[n]
            if folder not in prior:
                if n in PENDING:
                    assert row["status"]=="pending" and row["gap"]==PENDING[n]
                    row["additionalEvidence"]=folder
                else:
                    assert (n in NEW and row["status"]=="queued") or (n in PROMOTED and row["status"]=="pending" and row["gap"]==PROMOTED[n])
                    row.update(status="paid",reference=folder,gap=None)
            p.pop("Line",None);p.pop("Sha",None)
            for s in p["Steps"]:s.pop("Calls",None)
    assert set(PROMOTED)|NEW|set(PENDING)<=ids
    assert len(stack)==len(set(stack))==63
    counts=dict(Counter(r["status"] for r in rows))
    assert counts==dict(full=46,end=5,open=11,paid=308,pending=17,queued=350)
    def setup(tree):
        scope.BASE=scope.full.BASE=BASE
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for plans in inputs.values():
            for p in plans:
                q=book[p["Id"]]
                assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted({s["Stage"] for s in p["Steps"]})
        (tree/"ids.json").write_text(json.dumps(sorted(lookup)),encoding="utf8")
        (tree/"routes.json").write_text(json.dumps(inputs),encoding="utf8")
    result=driver.replay(HERE,BASE,[WORK/f for f in stack],setup,b.module(HAND/"contact-settlement").extra())
    n=sum(map(len,inputs.values()))
    assert result==dict(matched=n,rejected=738*len(inputs)-n,suites=len(inputs))
    (HERE/"apply-order.md").write_text("# 五版會合與分支補充層套用順序\n\n僅供獨立副本。所有入口保持關閉，順序按此次合驗。基準 "+BASE+"。\n\n"+
        "\n".join(f"{i}. [{f}](../../{f})" for i,f in enumerate(stack,1))+"\n",encoding="utf8",newline="\n")
    for era in ("hw","sb","shb","ew","dt"):
        out=[r for r in rows if r["era"]==era]
        (HERE/(era+"-quest-status.json")).write_text(json.dumps(out,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    assert (n,len(inputs))==(76,52)
    assert all(lookup[x]["status"]=="paid" for x in [67133,67142,67175,69212,69308,69544])
    assert lookup[70468]["status"]=="pending"
    hashes={f:hashlib.sha256((WORK/f).read_bytes().replace(b"\r\n",b"\n")).hexdigest() for f in stack}
    record=dict(hashes=hashes,base=BASE,live=False,registered=False,counts=counts,patches=stack,results=result,suites=evidence)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result,counts)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
