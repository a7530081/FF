"""Use only committed source plus the unregistered proposals and a disposable test character."""
from pathlib import Path
import json
import shutil
import sys

HERE=Path(__file__).resolve().parent
HAND=HERE.parents[1]/"expansion-handoff"
SERVICE=HAND/"duty-service"
BASE="1370795"
sys.path.insert(0,str(SERVICE))
import scope
from scope import driver,read
scope.full.BASE=BASE


def main():
    meta=read(HERE.parent/"70284-bridge/verified.json")
    assert meta["areas"]["4"]==dict(slot=23,pc=248,zone=1181,stagePC=245,bit=1,needsSeqZero=True)
    assert [r["content"] for r in meta["duties"]]==[91,20091]
    assert meta["hostDispatch"]=="OPEN" and not meta["automaticCompletion"]
    def setup(tree):
        rows=scope.extract(tree)
        assert rows==read(SERVICE/"scope.json")
        assert [r["sha256"] for r in rows if r["quest"]==70284]==[meta["definitionSha256"]]*2
        q,=[q for q in read(tree/driver.BOOK/"complete.json")["quests"] if q["questId"]==70284]
        assert [r["seq"] for r in q["steps"]]==[r["stage"] for r in meta["route"]]==[0,1,2,3,4,5,6,255]
        assert [i["itemId"] for i in q["rewards"]["optionalItems"]]==[39872,39873,39874,5825]
        shutil.copyfile(HERE/"BeforeChain.cs.in",tree/"src/Reimagined.Runs/LunarFixture.cs")
    extra=["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",
           driver.BOOK/"quest-exp.json",driver.BOOK/"playable.json"]
    name="LunarRoute.cs.in"
    body=(HERE/name).read_text(encoding="utf8").rstrip().splitlines()
    p="src/Reimagined.Runs/LunarRoute.cs"
    patch=HERE/"lunar.patch"
    patch.write_text("\n".join([f"diff --git a/{p} b/{p}","new file mode 100644","--- /dev/null","+++ b/"+p,
                     f"@@ -0,0 +1,{len(body)} @@",*["+"+line for line in body]])+"\n",encoding="utf8",newline="\n")
    stack=[SERVICE/"duty-service.patch",HAND/"duty-talk-service/contact.patch",HAND/"territory-dispatch/dispatch.patch",
           HAND/"duty-turn-in/turn-in.patch",patch]
    result=driver.replay(HERE,BASE,stack,setup,extra)
    assert len(result["paths"])==4
    record=dict(base=BASE,synthetic=True,live=False,registered=False,
                stack=[p.relative_to(HAND.parent).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)


if __name__=="__main__":
    main()
