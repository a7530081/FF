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
BASE="5525a4fe"
FOLDERS=["expansion-handoff/three-inquiries","dt-base/arrival-signals","shb-base/arrival-talks","ew-base/find-actors"]
PENDING={}
PROMOTED={}
NEW={67143,67174,67772,68004,68048,70407,70469,69182,69178,69902,69958}
def run():
    old=HAND/"meeting-coverage"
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
            assert id0==69971
            tail[0]="expansion-handoff/meeting-coverage/only-69971.patch"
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
    battle=read(HAND/"battle-transitions/verified.json")
    assert battle["patches"][:-1]==common and battle["result"]["advanced"]==45
    stack.append(battle["patches"][-1])
    assert len(stack)==len(set(stack))==68
    battleIds={p["Quest"] for p in battle["plans"]}
    assert len(battleIds)==45 and all(lookup[n]["status"]=="queued" for n in battleIds)
    for n in battleIds:lookup[n]["transitionEvidence"]="expansion-handoff/battle-transitions"
    for f,d in previous["hashes"].items():
        assert hashlib.sha256((WORK/f).read_bytes().replace(b"\r\n",b"\n")).hexdigest()==d
    counts=dict(Counter(r["status"] for r in rows))
    assert counts==dict(full=46,end=5,open=11,paid=319,pending=17,queued=339)
    def setup(tree):
        scope.BASE=scope.full.BASE=BASE
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for plans in inputs.values():
            for p in plans:
                q=book[p["Id"]]
                assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted({s["Stage"] for s in p["Steps"]})
        (tree/"battles.json").write_text(json.dumps(battle["plans"]),encoding="utf8")
        (tree/"ids.json").write_text(json.dumps(sorted(lookup)),encoding="utf8")
        (tree/"routes.json").write_text(json.dumps(inputs),encoding="utf8")
    result=driver.replay(HERE,BASE,[WORK/f for f in stack],setup,b.module(HAND/"contact-settlement").extra())
    n=sum(map(len,inputs.values()))
    assert result==dict(matched=n,rejected=738*len(inputs)-n,suites=len(inputs))
    (HERE/"apply-order.md").write_text("# 五版到區與戰鬥補充層套用順序\n\n僅供獨立副本。所有入口保持關閉，順序按此次合驗。基準 "+BASE+"。\n\n"+
        "\n".join(f"{i}. [{f}](../../{f})" for i,f in enumerate(stack,1))+"\n",encoding="utf8",newline="\n")
    for era in ("hw","sb","shb","ew","dt"):
        out=[r for r in rows if r["era"]==era]
        (HERE/(era+"-quest-status.json")).write_text(json.dumps(out,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    assert (n,len(inputs))==(87,56)
    assert all(lookup[x]["status"]=="paid" for x in [67133,67142,67175,69212,69308,69544])
    assert lookup[70468]["status"]=="pending"
    hashes={f:hashlib.sha256((WORK/f).read_bytes().replace(b"\r\n",b"\n")).hexdigest() for f in stack}
    record=dict(battleSteps=sorted(battleIds),hashes=hashes,base=BASE,live=False,registered=False,counts=counts,patches=stack,results=result,suites=evidence)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result,counts)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
