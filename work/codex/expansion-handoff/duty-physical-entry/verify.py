from pathlib import Path
import sys
import json
from collections import defaultdict,Counter
HERE=Path(__file__).resolve().parent
HAND=HERE.parent
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as batch
from verify import driver,scope,read
BASE="469c81c"


def inputs():
    phys=read(HAND/"duty-dawn-bindings/verified.json")
    msg=read(HAND/"duty-open-messages/verified.json")
    chains=defaultdict(list)
    messages={(r["quest"],r["stage"]):r for r in msg["rows"]}
    assert len(messages)==73 and len(phys["chains"])==76
    for p in phys["chains"]:
        chains[p["quest"],p["stage"]].append(p)
    data=[]
    rows=[]
    def cs(raw):
        return "new("+",".join(json.dumps(x) for x in raw.values())+")"
    for b in batch.module(HAND/"duty-service").bindings():
        key=(b["quest"],b["stage"])
        m=messages.pop(key)
        assert [m[f] for f in ("cfc","content","zone")]==[b[f] for f in ("cfc","content","zone")]
        expected=None
        if m["status"]=="sameContent":
            v=m["message"]
            image=v["earlierScreen"]["args"][0]["value"] if v["method"]=="LogMessageContentOpen" else v["args"][1]["value"]
            assert v["args"][0]["value"]==b["content"] and image>0
            expected=dict(scene=v["scene"],method=v["method"],content=b["content"],image=image)
        else:
            assert (key[0],m["status"]) in ((68025,"differentContent"),(67881,"noCall"))
        found=[]
        for p in chains.pop(key):
            assert [p[k] for k in ("cfc","content","instanceZone","slot")]==[b[k] for k in ("cfc","content","zone","slot")]
            obj={k:p[k] for k in ("zone","level","eobj","handler","arraySlot","guide")}
            others=[v for v in p["guideOptions"] if v["content"]!=p["content"]]
            if p["located"]:
                assert p["level"]>0 and p["zone"]>0
                found.append(cs(obj))
            else:
                assert p["level"] is None and p["zone"] is None
                obj.update(level=0,zone=0)
            data.append(dict(**b,obj=obj,other=others,located=p["located"],expected=expected))
        assert found
        rows.append("        [(%d,%d)]=new(%d,%d,%d,%d,%s,[%s]),"%(
            *key,b["cfc"],b["content"],b["zone"],b["slot"],cs(expected) if expected else "null",",".join(found)))
    assert not chains and not messages
    return data,rows


def main():
    records,lines=inputs()
    scope.BASE=scope.full.BASE=BASE
    patch=driver.patch(HERE,"physical.patch","PhysicalDuty.cs.in",lines)
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        (tree/"entries.json").write_text(json.dumps(records),encoding="utf8")
    result=driver.replay(HERE,BASE,[HAND/"duty-service/duty-service.patch",patch],setup,["data/jobs",driver.BOOK/"quest-exp.json"])
    assert result["accepted"]==75 and result["missing"]==1 and result["messages"]==71 and result["unresolved"]==2
    out=dict(base=BASE,synthetic=True,registered=False,live=False,realAdmissions=0,physicalRequired="OPEN",result=result)
    (HERE/"verified.json").write_text(json.dumps(out,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)


if __name__=="__main__":
    main()
