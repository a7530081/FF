"""Fresh 5,239-entry replay in an isolated directory. Only the immediate predecessor is preloaded."""
from pathlib import Path
import json
import shutil
import sys

HERE=Path(__file__).resolve().parent
HAND=HERE.parents[1]/"expansion-handoff"
SERVICE=HAND/"duty-service"
BASE="ed2ab14"
sys.path.insert(0,str(SERVICE))
import scope
from scope import driver,read
scope.full.BASE=BASE


def main():
    tail=read(HERE.parent/"68610-follow/verified.json")
    assert tail["area"]["area"]==759 and tail["area"]["slot"]==20 and tail["talk"]["bindings"]==[7348673,7348679]
    assert tail["gate"]["promptScenes"]==[5,33] and (tail["finish"]["gil"],tail["finish"]["other"])==(3000,0)
    def setup(tree):
        rows=scope.extract(tree)
        assert rows==read(SERVICE/"scope.json")
        assert [r["sha256"] for r in rows if r["quest"]==68610]==[tail["definitionHash"]]
        q,=[q for q in read(tree/driver.BOOK/"complete.json")["quests"] if q["questId"]==68610]
        assert [r["seq"] for r in q["steps"]]==[0,1,2,3,4,5,6,7,255]
        assert q["issuer"]["enpcBaseId"]==1024999 and q["receiver"]["enpcBaseId"]==1025597
        assert not q["rewards"]["items"] and not q["rewards"]["optionalItems"]
        shutil.copyfile(HAND.parent/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/MoonFixture.cs")
    extra=["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",
           driver.BOOK/"quest-exp.json",driver.BOOK/"playable.json"]
    body=(HERE/"FullMoon.cs.in").read_text(encoding="utf8").rstrip().splitlines()
    p="src/Reimagined.Runs/FullMoon.cs"
    patch=HERE/"route.patch"
    patch.write_text("\n".join([f"diff --git a/{p} b/{p}","new file mode 100644","--- /dev/null","+++ b/"+p,
                     f"@@ -0,0 +1,{len(body)} @@",*["+"+line for line in body]])+"\n",encoding="utf8",newline="\n")
    stack=[SERVICE/"duty-service.patch",HAND/"duty-talk-service/contact.patch",
           HAND/"territory-dispatch/dispatch.patch",patch]
    result=driver.replay(HERE,BASE,stack,setup,extra)
    assert result["stages"]==[1,2,3,4,5,6,7,255]
    record=dict(base=BASE,synthetic=True,live=False,registered=False,
                stack=[p.relative_to(HAND.parent).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)


if __name__=="__main__":
    main()
