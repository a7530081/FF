"""One-command private replay. No network, build, source checkout, game or server."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse,hashlib,json,sys,subprocess
HERE=Path(__file__).resolve().parent
HAND=HERE.parent
WORK=HAND.parent
PATCHES=[WORK/"hw-base/optional-objectives/display.patch",WORK/"hw-base/optional-objective-arity/display.patch",
         HAND/"optional-objective-args/display.patch",HAND/"optional-item-objectives/display.patch",HAND/"optional-custom-objectives/custom-display.patch",
         HAND/"optional-other-objectives/display.patch",HAND/"optional-objective-checks/checks.patch"]

def main(example=False):
    own=HERE/"catalog.patch"
    src=(HERE/"catalog.py").read_text("utf-8-sig").splitlines()
    name="tools/optional_objective_catalog/catalog.py"
    own.write_text(f"diff --git a/{name} b/{name}\nnew file mode 100644\n--- /dev/null\n+++ b/{name}\n@@ -0,0 +1,{len(src)} @@\n"+"".join("+"+l+"\n" for l in src),"utf8",newline="\n")
    with TemporaryDirectory(dir=HERE) as td:
        tree=Path(td);subprocess.run(["git","init","-q"],cwd=tree,check=True)
        for patch in [*PATCHES,own]:
            subprocess.run(["git","apply","--check",patch],cwd=tree,check=True);subprocess.run(["git","apply",patch],cwd=tree,check=True)
        sys.path[:0]=[str(tree/"tools"),str(tree/"tools/optional_objective_catalog")]
        # Import from the applied proposal, not the authoring copy.
        from catalog import Snapshot,evaluate
        if example:
            sample=Snapshot(27,58,67105,5,0,11,{("GetQuestUI16A",):223,("GetNeedDailySupplyPoint",):(224,13)})
            print(evaluate(27,58,67105,5,0,sample,enabled=True));return
        import probe
        result=probe.verify(WORK)
    result["patches"]=[dict(path=p.relative_to(WORK).as_posix(),sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in PATCHES]
    (HERE/"verified.json").write_text(json.dumps(result,ensure_ascii=False,indent=1)+"\n","utf8")
    print(json.dumps(result["tests"],ensure_ascii=False))
if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--example",action="store_true");main(parser.parse_args().example)
