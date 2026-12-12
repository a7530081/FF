from pathlib import Path
import sys
import json
import shutil

HERE=Path(__file__).resolve().parent
HAND=HERE.parent
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as batch
from verify import driver,scope,read
BASE="9104c2ff"


import subprocess
WORK=HAND.parent
def reviewed_catalog(tree):
    import shutil
    from hashlib import sha256
    stable=scope.full.stable
    temp=tree/"book"
    temp.mkdir()
    shutil.copyfile(stable.HERE/"stable.patch",tree/"stable.patch")
    stable.HERE=tree
    shared=stable.isolate(temp)
    full=shared.module("full",HAND/"full-named-catalog/verify.py")
    assert full.common is shared
    def compose(ref,name):
        full.BASE=ref
        dst=tree/name
        dst.mkdir()
        book,_,_,report=full.compose(dst)
        return shared.read(book/"catalog.json"),report["sha256"]
    old,original=compose("052d98a7","reviewed")
    assert original in {read(HAND/"multi-talk-audit/verified.json")["fullDigest"],"cb11a72a78e3f95847b7f8e4a7a8a060652ea86fe7dd6581dd216cd0be22dffc"}
    rows,current=compose(BASE,"whole")
    def playable(ref):
        return json.loads(subprocess.check_output(["git","show",ref+":data/original-client/quests/playable.json"],cwd=WORK))
    a,c=playable("052d98a7"),playable(BASE)
    extra=c["quests"][len(a["quests"]):]
    assert [x["questId"] for x in extra]==[66284,66086]
    assert dict(c,quests=c["quests"][:-2])==a
    replaced={x["questId"]:x for x in extra}
    assert len(rows["quests"])==5239 and rows["registered"] is False
    diff=[x["questId"] for x,y in zip(old["quests"],rows["quests"],strict=True) if x!=y]
    print("catalog diff",diff,original,current,flush=True)
    assert set(diff)==set(replaced)
    assert dict(old,quests=[replaced.get(x["questId"],x) for x in old["quests"]])==rows
    (tree/driver.BOOK).mkdir(exist_ok=True,parents=True)
    shared.write(tree/driver.BOOK/"complete.json",rows)
    (HERE/"catalog-check.json").write_text(json.dumps(dict(source="052d98a7",base=BASE,original=original,current=current,changed=diff,unchanged=5239-len(diff)),indent=1)+"\n",encoding="utf8")
scope.full.catalog=reviewed_catalog

def main():
    bindings=batch.module(HAND/"duty-service").bindings()
    pairs=batch.module(HAND/"duty-double").pairs()
    scope.full.BASE=scope.BASE=BASE
    traces={r["cfc"]:r for r in batch.objective_cases(bindings)}
    rows=[dict(first=traces[p["first"]["cfc"]],second=traces[p["second"]["cfc"]]) for p in pairs]
    assert sum(bool(r["first"]["candidate"]) for r in rows)==7
    assert all(not r["second"]["candidate"] for r in rows)
    rows=[r for r in rows if r["first"]["cfc"] in (659,827,1027)]
    assert len(rows)==3
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        (tree/"matches.json").write_text(json.dumps(rows),encoding="utf8")
        shutil.copyfile(HERE/"Fixture.cs.in",tree/"src/Reimagined.Runs/ObjectiveFixture.cs")
    path=HAND/"duty-paired-evidence/paired-objective.patch"
    stack=[HAND/"duty-service/duty-service.patch",HAND/"duty-evidence/objective-win.patch",
           HAND/"duty-admission/admission.patch",path]
    result=driver.replay(HERE,BASE,stack,setup,["data/jobs",driver.BOOK/"quest-exp.json"])
    assert result["admitted"]==3 and result["unsupported"]==3
    proof=dict(base=BASE,registered=False,live=False,synthetic=True,stack=[p.relative_to(HAND).as_posix() for p in stack],
               result=result)
    (HERE/"verified.json").write_text(json.dumps(proof,indent=1)+"\n",encoding="utf8",newline="\n")
    print({k:v for k,v in result.items() if k!="paths"})


if __name__=="__main__":
    main()
