from pathlib import Path
import sys,json,hashlib
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="cd242cec"
sys.path.insert(0,str(WORK/"hw-base/67153-service"))
from walking import scope,driver,read,write_patch,batch
def run():
    scope.BASE=scope.full.BASE=BASE
    data=read(HERE.parent/"battle-replay/verified.json")
    patch=write_patch(HERE/"receipts.patch","RedReceipts",(HERE/"Rule.cs.in").read_text(encoding="utf8"))
    stack=[WORK/x for x in data["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        dst=tree/"src/Reimagined.Runs"
        (dst/"BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
        old=(HERE.parent/"battle-replay/Fixture.cs.in").read_text(encoding="utf8")
        (dst/"Fixture.cs").write_text("namespace Reimagined.Runs;\npublic sealed partial class RunService\n{\n    public bool TestOrdinary"+old.split("    public bool TestOrdinary")[1],encoding="utf8")
        for name,key in [("returns","plans"),("cases","cases")]:
            (tree/(name+".json")).write_text(json.dumps(data[key]),encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,batch.module(HAND/"contact-settlement").extra())
    assert result["paid"]==16 and result["expired"]==5 and result["high"]==11 and result["total"]==31516
    proof=dict(base=BASE,live=False,registered=False,synthetic=True,quests=[p["Quest"] for p in data["plans"]],
        patches=[p.relative_to(WORK).as_posix()for p in stack],sha256LF={p.name:hashlib.sha256(p.read_text(encoding="utf8").encode()).hexdigest()for p in stack},result=result)
    (HERE/"verified.json").write_bytes((json.dumps(proof,indent=1)+"\n").encode())
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError()
    run()
