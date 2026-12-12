"""Extract derived interaction identities from the verified six-volume catalog."""
import json
import sys
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
HAND=HERE.parent
sys.path.insert(0,str(HAND/"stable-books"))
import replay as stable
BASE="9e64c5680b4c787c0f8ecc9c670825f13d691f0a"


def rebuild(tree):
    scope=tree/"scope"
    scope.mkdir()
    shutil.copyfile(stable.HERE/"stable.patch",tree/"stable.patch")
    stable.HERE=tree
    common=stable.isolate(scope)
    full=common.module("full",HAND/"full-named-catalog/verify.py")
    assert full.common is common
    full.BASE=BASE
    dst=tree/"whole"
    dst.mkdir()
    book,_,_,report=full.compose(dst)
    source=common.read(HAND/"multi-talk-audit/verified.json")
    assert report["sha256"]==source["fullDigest"]
    quests={q["questId"]:q for q in common.read(book/"catalog.json")["quests"]}
    result={}
    for r in source["rows"]:
        if r["tag"]!="independent-first" or set(r["todoQuantities"].values())!={1}:
            continue
        k=r["quest"]
        step,=[s for s in quests[k]["steps"] if s["seq"]==r["seq"]]
        assert step["type"]=="talk"
        result[k]=dict(seq=r["seq"],next=r["tests"][0]["next"],name=r["name"],targets=[{a:p[a] for a in ("enpcBaseId","territoryId","levelRow")} for p in step["targetEnpc"]],
                     todos=[dict(index=t["index"],counter=t.get("counter")) for t in step["todos"]],interactions=[dict(actor=i["actorId"],completes=i.get("completesStep"),
                     give=i.get("handsOverItems"),plan=i.get("playPlan"),source=i.get("source")) for i in step.get("interactions",[])])
    assert len(result)==12
    return result


if __name__=="__main__":
    with TemporaryDirectory(dir=HERE) as tmp:
        data=rebuild(Path(tmp))
    (HERE/"sample.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")
    for k,r in data.items():
        print(k,len(r['targets']),len(r['todos']),len(r['interactions']))
