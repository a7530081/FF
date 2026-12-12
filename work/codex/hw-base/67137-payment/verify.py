"""HQ settlement for a synthetic 67137 route. --static performs no build."""
import json,sys,runpy,shutil
from hashlib import sha256
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
DIALOGUE=HERE.parent/"67137-dialogue"
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="883b2545"

def collect():
    d=runpy.run_path(str(DIALOGUE/"verify.py"))
    lines,digest,body,stack=d["collect"]()
    read=d["read"]
    previous=read(DIALOGUE/"verified.json")
    assert previous["base"]==BASE and previous["result"]["stage"]==255
    assert previous["callbackSha256"]==digest
    dialogue=DIALOGUE/"dialogue.patch"
    assert sha256(dialogue.read_bytes().replace(b"\r\n",b"\n")).hexdigest()==previous["sha256"]
    assert previous["patches"]==[p.relative_to(WORK).as_posix() for p in stack+[dialogue]]
    evidence=read(HERE.parent/"67137-return/evidence.json")
    options=evidence["optionalItems"]
    assert [(x["itemId"],x["count"],x["hq"]) for x in options]==[(v,1,True) for v in (10982,11006,11030,11054,11078)]
    assert (evidence["gil"],evidence["expFactor"])==(1753,400)
    catalog=read(WORK.parents[1]/"data/original-client/items/items.json")
    items={row["id"]:row for row in catalog["rows"]}
    assert all(items[o["itemId"]]["canHq"] is True and items[o["itemId"]]["name"]==o["name"] for o in options)
    text=(HERE/"RaubahnPayment.cs.in").read_text(encoding="utf8")
    assert text.count("store.Mutate(")==1 and text.index("if(!enabled)")<text.index("store.Mutate(")
    assert "int[] ids=["+",".join(str(x["itemId"]) for x in options)+"];" in text
    assert "items.Add(inv,proof.Item,1,true)" in text and "p.Seq!=1" in text
    return d,lines,digest,stack+[dialogue],options,text

def run():
    if not __debug__:raise RuntimeError("assertions required")
    d,lines,digest,stack,options,text=collect()
    sys.path.insert(0,str(HERE.parent/"67153-service"))
    import walking
    patch=walking.write_patch(HERE/"payment.patch","RaubahnPayment",text)
    if sys.argv[1:]==["--static"]:
        print("Static OK: 5 HQ choices, complete dialogue dependency, isolated fixture; no compilation")
        return
    assert not sys.argv[1:]
    scope,driver,batch,read=(d[x] for x in ("scope","driver","batch","read"))
    scope.BASE=scope.full.BASE=BASE
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book=read(tree/driver.BOOK/"complete.json")
        q,=[x for x in book["quests"] if x["questId"]==67137]
        assert not q["enabled"] and [s["seq"] for s in q["steps"]]==[0,1,2,3,4,5,255]
        assert [(v["itemId"],v["count"]) for v in q["rewards"]["optionalItems"]]==[(v["itemId"],1) for v in options]
        assert not q["rewards"]["items"]
        (tree/"lines.json").write_text(json.dumps(lines),encoding="utf8")
        target=tree/"src/Reimagined.Runs"
        shutil.copyfile(HERE/"Fixture.cs.in",target/"PaymentSetup67137.cs")
        shutil.copyfile(HAND/"duty-reward-quality/Blocked.cs.in",target/"PaymentFull67137.cs")
    stack.append(patch)
    result=driver.replay(HERE,BASE,stack,setup,batch.module(HAND/"contact-settlement").extra())
    assert result["paid"]==result["full"]==result["conflicts"]==5 and result["denied"]>=150,result
    data=dict(base=BASE,registered=False,live=False,synthetic=True,callbackSha256=digest,quest=67137,
              route=[1,2,3,4,5,255],scene=34,onlyFromStage=1,options=options,result=result,
              patches=[p.relative_to(WORK).as_posix()for p in stack],sha256=sha256(patch.read_bytes()).hexdigest(),
              open=["live dispatch","host lock and receipt consumption","no resume from intermediate stages"])
    (HERE/"verified.json").write_text(json.dumps(data,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)

if __name__=="__main__":run()
