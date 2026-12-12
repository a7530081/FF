"""Generate from the reviewed candidate subset and compare the existing and enhanced API contracts."""
import json
from pathlib import Path
import shutil
import sys
import importlib.util

HERE=Path(__file__).resolve().parent
HAND=HERE.parent
SERVICE=HAND/"duty-service"
BASE="876fc9e"
sys.path.insert(0,str(SERVICE))
import scope
from scope import read,driver
scope.full.BASE=BASE


def main():
    rules=read(HAND/"duty-objective-roles/verified.json")["rows"]
    defs=read(HAND/"duty-return/verified.json")["bindings"]
    rows=[]
    cases=[]
    for r,b in zip(rules,defs,strict=True):
        q,stage,ic,z=r["binding"]
        assert (q,stage,ic,z,r["cfc"])==(b["quest"],b["sequence"],b["content"],b["instanceZone"],b["cfc"])
        texts=[v["text"] for v in r["objectives"]]
        candidate=r["candidate"]
        if candidate:
            assert [v["sub"] for v in r["objectives"]]==list(range(len(texts)))
            rows.append('        [%d]=new(%d,%d,%d,%d,%d,[%s],%d,%d),'%(
                b["cfc"],q,stage,ic,z,r["todo"],",".join(map(str,texts)),*candidate))
        group=b["area"]
        cases.append(dict(quest=q,stage=stage,content=ic,zone=z,cfc=b["cfc"],listener=b["listener"]["slot"],
                          todo=r["todo"] or 0,texts=texts,candidate=candidate,area=group and group["territory"],
                          slot=group and group["listener"]["slot"],zero=bool(group and group["needsSeqZero"])))
    assert len(rows)==26
    def setup(tree):
        assert scope.extract(tree)==read(SERVICE/"scope.json")
        shutil.copyfile(HAND/"duty-finish/Fixture.cs.in",tree/"src/Reimagined.Runs/ObjectiveFixture.cs")
        path=tree/"tools/duty-objective-roles/guard.py"
        spec=importlib.util.spec_from_file_location("audit_objective",path)
        g=importlib.util.module_from_spec(spec)
        sys.modules[spec.name]=g
        spec.loader.exec_module(g)
        for r in cases:
            s=g.Session(10,21,1000+r["cfc"],r["quest"],r["stage"],r["cfc"],r["content"],r["zone"])
            marks=[g.Mark(s,r["todo"],i,t,True) for i,t in enumerate(r["texts"])]
            d=g.Death(s,*(r["candidate"] or [0,0]),True)
            assert g.agrees(s,marks,d,g.Clear(s,True),enabled=True) is (True if r["candidate"] else None)
            assert g.agrees(s,marks,d,g.Clear(s,False),enabled=True) is not True
        (tree/"cases.json").write_text(json.dumps(cases),encoding="utf8")
    patch=driver.patch(HERE,"objective-win.patch","DutyObjective.cs.in",rows)
    result=driver.replay(HERE,BASE,[SERVICE/"duty-service.patch",HAND/"duty-objective-roles/roles.patch",patch],setup,
                         ["data/jobs",driver.BOOK/"quest-exp.json"])
    assert result["held"]==47 and result["passed"]==26
    out=dict(base=BASE,synthetic=True,registered=False,realVictories=0,result=result)
    (HERE/"verified.json").write_text(json.dumps(out,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)


if __name__=="__main__":
    main()
