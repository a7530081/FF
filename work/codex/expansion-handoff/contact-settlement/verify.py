from pathlib import Path
import json
import sys
import shutil
HERE=Path(__file__).resolve().parent
HAND=HERE.parent
WORK=HAND.parent
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as batch
from verify import driver,scope,read
BASE="f33250e"


def cases():
    raw=read(HAND/"contact-receivers/verified.json")
    reward={r["id"]:r for r in read(HAND/"duty-reward-quality/verified.json")["rows"] if not r["original"]}
    contacts=batch.module(HAND/"duty-talk-service").build()[0]
    keyed={r["quest"]:r for r in contacts if r["following"]==255 and r["candidate"]}
    assert len(keyed)==5 and set(keyed)==set(reward)|{69985}
    out=[]
    rules=[]
    for r in raw["rows"]+raw["open"]:
        q=r["quest"]
        t=keyed[q]
        assert (t["stage"],t["cfc"])==(r["sourceSeq"],r["cfc"])
        assert [t[f] for f in ("after","npc","place","level","contact","scene")]==[r["talk"][k] for k in ("stage","npc","area","level","slot","scene")]
        n=r["next"]
        assert n["previous"]==q and not n["autoAccept"]
        ok=q in reward
        if ok:
            plan=reward[q]
            assert plan["gil"]==r["gil"] and plan["exp"]==r["expFactor"] and not plan["items"]
            assert [(i["itemId"],i["count"],i["hq"]) for i in r["optional"]]==[(v["item"],v["count"],v["hq"]) for v in plan["optionalItems"]]
            fields=[r[k] for k in ("npc","level","area","slot","scene","needsZero","optionalCount")]
            fields.extend(n[k] for k in ("quest","npc","level","area"))
            rules.append(f'        [{q}]=new('+','.join(map(json.dumps,fields))+'),')
        out.append(dict(**t,ok=ok,receiver=r["npc"],receiverArea=r["area"],marker=r["level"],endSlot=r["slot"],
                        endScene=r["scene"],endZero=r["needsZero"],gil=r["gil"],options=r["optional"],
                        next=n["quest"],issuer=n["npc"],issuerArea=n["area"],issuerLevel=n["level"]))
    return out,rules


def stack():
    return [HAND/"duty-service/duty-service.patch",HAND/"duty-talk-service/contact.patch",
            HAND/"territory-dispatch/dispatch.patch",HAND/"duty-turn-in/turn-in.patch",
            WORK/"ew-base/70284-service/lunar.patch",HAND/"duty-reward-quality/quality.patch",HERE/"settle.patch"]


def data(tree,records):
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"contacts.json").write_text(json.dumps(records),encoding="utf8")
    shutil.copyfile(HERE/"Fixture.cs.in",tree/"src/Reimagined.Runs/TestContact.cs")


def extra():
    return ["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",
            driver.BOOK/"quest-exp.json",driver.BOOK/"playable.json"]


def main():
    records,rows=cases()
    scope.BASE=scope.full.BASE=BASE
    driver.patch(HERE,"settle.patch","ContactSettlement.cs.in",rows)
    result=driver.replay(HERE,BASE,stack(),lambda tree:data(tree,records),extra())
    assert result["paid"]==8 and result["held"]==1 and result["high"]==4 and result["next"]==8
    proof=dict(base=BASE,live=False,synthetic=True,registered=False,
               patches=[p.relative_to(WORK).as_posix() for p in stack()],result=result)
    (HERE/"verified.json").write_text(json.dumps(proof,indent=1)+"\n",encoding="utf8",newline="\n")
    print({k:v for k,v in result.items() if k!="paths"})


if __name__=="__main__":
    main()
