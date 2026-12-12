"""Read TC rewards, then exercise the previous and quality-aware routes in different characters."""
import json
from pathlib import Path
import sys
import shutil
from tempfile import TemporaryDirectory
HERE=Path(__file__).resolve().parent
HAND=HERE.parent
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as batch
from verify import driver,scope,read
BASE="4ddda22"
ADDED={67152,68025,68719,70907}


def audit():
    links=batch.module(HAND/"duty-stage-links")
    sys.path.insert(0,str(HAND.parent/"systems/solo-round2"))
    from native import rows as tc
    eligible={r["quest"] for r in read(HAND/"duty-receivers/verified.json")["rows"]}
    ids=eligible|ADDED
    books=links.definitions(ids|{70000})[0]
    fields={"GilReward","ExpFactor","ItemRewardType","OtherReward"}
    for k,n in (("Reward",7),("ItemCountReward",7),("RewardStain",7),("OptionalItemReward",5),
                ("OptionalItemCountReward",5),("OptionalItemIsHQReward",5),("OptionalItemStainReward",5)):
        fields.update(f"{k}[{i}]" for i in range(n))
    raw=links.u.native("Quest",ids,fields)
    assert set(raw)==ids and len(ids)==46
    items=tc("Item",["Name","CanBeHq"],{i["itemId"] for k in ids
             for t in ("items","optionalItems") for i in books[k]["rewards"][t]})
    rows=[]
    for k in sorted(ids):
        r=raw[k]
        w=books[k]["rewards"]
        assert r["ItemRewardType"]==1 and r["OtherReward"] in (0,2)
        assert w["gil"]==r["GilReward"] and w["expFactor"]==r["ExpFactor"]
        row=dict(id=k,gil=w["gil"],exp=w["expFactor"],original=k in eligible)
        for key,count,opt in (("items",7,False),("optionalItems",5,True)):
            rewards=[]
            for slot in range(count):
                item=r[("OptionalItemReward" if opt else "Reward")+f"[{slot}]"]
                qty=r[("OptionalItemCountReward" if opt else "ItemCountReward")+f"[{slot}]"]
                stain=r[("OptionalItemStainReward" if opt else "RewardStain")+f"[{slot}]"]
                assert stain==0
                if not item:continue
                v=items[item]
                # No fixed reward in this set is quality-capable. Never infer a flag for fixed gear.
                if not opt:assert not v["CanBeHq"]
                hq=bool(opt and r[f"OptionalItemIsHQReward[{slot}]"])
                assert qty>0 and (not hq or v["CanBeHq"])
                projection=w[key][len(rewards)]
                assert (item,v["Name"],qty,hq)==(projection["itemId"],projection["name"],projection["count"],projection.get("hq",False))
                assert slot==len(rewards)
                rewards.append(dict(item=item,count=qty,hq=hq))
            assert len(w[key])==len(rewards)
            row[key]=rewards
        rows.append(row)
    return rows


def render(rows):
    def list_cs(entries):
        return "["+",".join('new(%d,%d,%s)'%(p["item"],p["count"],json.dumps(p["hq"])) for p in entries)+"]"
    return ["        [%d]=new(%d,%d,%s,%s),"%(r["id"],r["gil"],r["exp"],list_cs(r["items"]),list_cs(r["optionalItems"])) for r in rows]


def main():
    rows=audit()
    older=batch.module(HAND/"duty-turn-in")
    older.BASE=scope.full.BASE=scope.BASE=BASE
    cases=older.build()[0]
    patch=driver.patch(HERE,"quality.patch","QualityDuty.cs.in",render(rows))
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        shutil.copyfile(HAND/"duty-finish/Fixture.cs.in",tree/"src/Reimagined.Runs/QualityFixture.cs")
        shutil.copyfile(HERE/"Blocked.cs.in",tree/"src/Reimagined.Runs/QualityControl.cs")
        for name,data in (("cases",cases),("rewards",rows)):
            (tree/(name+".json")).write_text(json.dumps(data),encoding="utf8")
    extra=["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",
           driver.BOOK/"quest-exp.json",driver.BOOK/"playable.json","data/original-client/travel","config/travel/flight.json"]
    with TemporaryDirectory(dir=HERE) as tmp:
        stack=[HAND/"duty-service/duty-service.patch",HAND/"duty-turn-in/turn-in.patch",patch,older.flight(tmp)]
        result=driver.replay(HERE,BASE,stack,setup,extra)
    assert result["held"]==7 and result["paid"]==74 and result["hq"]==13 and result["wrongBefore"]==13
    assert result["wind"]==9 and len({p["id"] for p in result["paths"]})==42
    out=dict(base=BASE,registered=False,live=False,synthetic=True,rows=rows,result=result)
    (HERE/"verified.json").write_text(json.dumps(out,indent=1)+"\n",encoding="utf8",newline="\n")
    print({k:v for k,v in result.items() if k!="paths"})


if __name__=="__main__":
    main()
