"""Synthetic host admission checks for the ten contiguous pairs, with the existing duty rule."""
from collections import Counter
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import shutil
import sys

HERE=Path(__file__).resolve().parent
HAND=HERE.parent
BASE="855a7c5fe9df9cb1a3141f7f9cfc6dece172fe86"
spec=importlib.util.spec_from_file_location("double_duty",HAND/"duty-double/verify.py")
double=importlib.util.module_from_spec(spec)
spec.loader.exec_module(double)
scope=double.scope
scope.BASE=scope.full.BASE=BASE
driver=scope.driver
read=scope.read


def main():
    baseline=read(HAND/"duty-double/verified.json")["result"]
    assert baseline["trustBoundary"]==10
    pairs=double.pairs()
    assert len(pairs)==10
    records=[f'        [{p["first"]["quest"]}]=new({p["first"]["stage"]},{p["second"]["stage"]}),'
             for p in pairs]
    patch=driver.patch(HERE,"admission.patch","PairedAdmission.cs.in",records)
    original=HAND/"duty-service/duty-service.patch"
    fixture=HAND/"duty-finish/Fixture.cs.in"
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        (tree/"paired.json").write_text(json.dumps(pairs),encoding="utf8")
        shutil.copyfile(fixture,tree/"src/Reimagined.Runs/IsolatedDutyFixture.cs")
    result=driver.replay(HERE,BASE,[original,patch],setup,["data/jobs",driver.BOOK/"quest-exp.json"])
    assert result["fullyReused"]==result["staleAttempt"]==10 and result["expired"]==9
    for pre,post in zip(baseline["paths"],result["paths"],strict=True):
        assert (pre["id"],pre["stages"][-1],pre["end"])==(post["id"],post["after"],post["type"])
    assert Counter(p["type"] for p in result["paths"])=={"report":4,"talk":5,"unresolved":1}
    report=dict(base=BASE,registered=False,synthetic=True,realWins=0,localDistinctInstancePolicy=True,
                baselineReused=baseline["trustBoundary"],rejectedTotal=sum(result["rejected"].values()),
                dependencies={p.relative_to(HAND).as_posix():sha256(p.read_bytes()).hexdigest()
                              for p in (original,patch,fixture)},result=result)
    (HERE/"verified.json").write_text(json.dumps(report,indent=1)+"\n",encoding="utf8",newline="\n")
    print({k:v for k,v in result.items() if k!="paths"},report["rejectedTotal"])


if __name__=="__main__":
    main()
