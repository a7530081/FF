from pathlib import Path
import sys
import json
import shutil

HERE=Path(__file__).resolve().parent
HAND=HERE.parent
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as batch
from verify import driver,scope,read
BASE="8247560"


def main():
    bindings=batch.module(HAND/"duty-service").bindings()
    pairs=batch.module(HAND/"duty-double").pairs()
    scope.full.BASE=scope.BASE=BASE
    traces={r["cfc"]:r for r in batch.objective_cases(bindings)}
    rows=[dict(first=traces[p["first"]["cfc"]],second=traces[p["second"]["cfc"]]) for p in pairs]
    assert sum(bool(r["first"]["candidate"]) for r in rows)==7
    assert all(not r["second"]["candidate"] for r in rows)
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        (tree/"matches.json").write_text(json.dumps(rows),encoding="utf8")
        shutil.copyfile(HAND/"duty-finish/Fixture.cs.in",tree/"src/Reimagined.Runs/ObjectiveFixture.cs")
    src=(HERE/"PairedObjective.cs.in").read_text(encoding="utf8").rstrip().splitlines()
    name="src/Reimagined.Runs/PairedObjective.cs"
    path=HERE/"paired-objective.patch"
    path.write_text("\n".join([f"diff --git a/{name} b/{name}","new file mode 100644","--- /dev/null","+++ b/"+name,
                     f"@@ -0,0 +1,{len(src)} @@",*["+"+line for line in src]])+"\n",encoding="utf8",newline="\n")
    stack=[HAND/"duty-service/duty-service.patch",HAND/"duty-evidence/objective-win.patch",
           HAND/"duty-admission/admission.patch",path]
    result=driver.replay(HERE,BASE,stack,setup,["data/jobs",driver.BOOK/"quest-exp.json"])
    assert result["admitted"]==7 and result["unsupported"]==13
    proof=dict(base=BASE,registered=False,live=False,synthetic=True,stack=[p.relative_to(HAND).as_posix() for p in stack],
               result=result)
    (HERE/"verified.json").write_text(json.dumps(proof,indent=1)+"\n",encoding="utf8",newline="\n")
    print({k:v for k,v in result.items() if k!="paths"})


if __name__=="__main__":
    main()
