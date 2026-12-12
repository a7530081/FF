"""Rebuild one 5239-quest book and follow both results in one isolated service character per chain."""
from collections import Counter
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import shutil
import sys

HERE=Path(__file__).resolve().parent
HAND=HERE.parent
OLD=HAND/"duty-service"
BASE="876fc9e427e2e7a9288a317830af363ba564736d"
sys.path.insert(0,str(OLD))
import scope
scope.BASE=scope.full.BASE=BASE
driver=scope.driver
read=scope.read
spec=importlib.util.spec_from_file_location("single_duty",OLD/"verify.py")
previous=importlib.util.module_from_spec(spec)
spec.loader.exec_module(previous)


def pairs():
    rows=previous.bindings()
    endpoints={(r["quest"],r["seq"]):r for r in read(OLD/"scope.json")}
    lookup={(r["quest"],r["stage"]):r for r in rows}
    out=[]
    missing=[]
    for first in rows:
        if first["afterType"]!="unresolved":continue
        q=first["quest"]
        second=lookup.get((q,first["after"]))
        if second is None:
            missing.append((q,first["after"]))
            continue
        assert first["stage"]+2==second["stage"] and first["area"] is not None
        assert first["cfc"]!=second["cfc"] and first["content"]!=second["content"]
        a,b=[endpoints[q,r["stage"]] for r in (first,second)]
        assert a["sha256"]==b["sha256"] and a["steps"][-1]==b["steps"][0]
        out.append(dict(first=first,second=second,soloZone=1013 if q==70000 else 0))
    assert missing==[(70000,5)]
    assert len(out)==10 and {p["first"]["quest"] for p in out}=={
        67205,68089,69179,69190,69985,70000,70481,70495,70840,70907}
    assert [r["stage"] for r in rows if r["quest"]==70284]==[1,5] and lookup[70284,1]["afterType"]=="talk"
    solo,=[r for r in read(HAND/"director-families/bindings.json") if r["quest"]==70000]
    assert solo==dict(quest=70000,sequence=5,content=5047,cfc=798)
    sys.path.insert(0,str(HAND.parent/"systems/solo-round2"))
    from native import rows as tc
    assert tc("ContentFinderCondition",["TerritoryType","Content"],{798})[798]==dict(TerritoryType=1013,Content=5047)
    assert tc("InstanceContent",["ContentFinderCondition"],{5047})[5047]["ContentFinderCondition"]==798
    return out


def main():
    data=pairs()
    patch=OLD/"duty-service.patch"
    fixture=HAND/"duty-finish/Fixture.cs.in"
    def setup(tree):
        assert scope.extract(tree)==read(OLD/"scope.json")
        (tree/"paired.json").write_text(json.dumps(data),encoding="utf8")
        shutil.copyfile(fixture,tree/"src/Reimagined.Runs/IsolatedDutyFixture.cs")
    result=driver.replay(HERE,BASE,[patch],setup,["data/jobs",driver.BOOK/"quest-exp.json"])
    assert len(result["paths"])==10 and result["archiveReturns"]==9 and result["opens"]==50
    assert result["twoSlots"]==2 and result["direct"]==result["openSolo"]==1
    for row,trace in zip(data,result["paths"],strict=True):
        a,b=row["first"],row["second"]
        stages=[a["stage"],a["stage"]+1,b["stage"]]
        if b["area"] is not None:stages.append(b["stage"]+1)
        stages.append(b["after"])
        assert trace==dict(id=a["quest"],firstCfc=a["cfc"],secondCfc=b["cfc"],stages=stages,end=b["afterType"])
    end=Counter(t["end"] for t in result["paths"])
    assert end=={"report":4,"talk":5,"unresolved":1}
    report=dict(base=BASE,registered=False,synthetic=True,realWins=0,
                sourceDigest=read(HAND/"multi-talk-audit/verified.json")["fullDigest"],
                dependencies={p.relative_to(HAND).as_posix():sha256(p.read_bytes()).hexdigest() for p in (patch,fixture)},
                following=end,openSolo=dict(quest=70000,sequence=5,cfc=798,content=5047,territory=1013),
                result=result)
    (HERE/"verified.json").write_text(json.dumps(report,indent=1)+"\n",encoding="utf8",newline="\n")
    print({k:v for k,v in result.items() if k!="paths"},dict(end))


if __name__=="__main__":
    main()
