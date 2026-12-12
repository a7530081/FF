"""Inspect compiled default-off plans in one independent service build."""
from pathlib import Path
from collections import Counter
import sys,re,hashlib,json
HERE=Path(__file__).resolve().parent
HAND=HERE.parents[1]/"expansion-handoff"
WORK=HAND.parent
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,driver,read
BASE="883b2545"

def run():
    scope.BASE=scope.full.BASE=BASE
    sys.path.insert(0,str(WORK/"hw-base/67153-service"))
    import walking
    patch=walking.write_patch(HERE/"trail.patch","SnowTrail67124",(HERE/"SnowTrail67124.cs.in").read_text(encoding="utf8"))
    stack=[WORK/p for p in read(WORK/"hw-base/battle-returns/verified.json")["patches"]]+[patch]
    scope.BASE=scope.full.BASE=BASE
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        row,=[x for x in read(tree/driver.BOOK/"complete.json")["quests"] if x["questId"]==67124]
        assert not row["enabled"] and row["requirements"]["categoryId"]==142
        assert row["issuer"]["levelRow"]==5856592 and row["receiver"]["levelRow"]==5856624
        assert not row["rewards"]["systemRewards"]
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["paid"]==1 and result["denied"]>80,result
    record=dict(base=BASE,registered=False,live=False,synthetic=True,quest=67124,result=result,
        patches=[p.relative_to(WORK).as_posix()for p in stack],sha256=hashlib.sha256(patch.read_bytes().replace(b"\r\n",b"\n")).hexdigest())
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
