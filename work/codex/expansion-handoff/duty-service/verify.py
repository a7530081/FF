"""Use the same 5239-entry catalog as the cross-expansion proposals. Disposable fixture only."""
import json
from collections import Counter
from pathlib import Path
import shutil
import subprocess
import sys
from scope import BASE,HAND,HERE,read,extract,driver

def bindings():
    endpoints=read(HERE/"scope.json")
    data=read(HAND/"duty-return/verified.json")["bindings"]
    out=[]
    for r,row in zip(data,endpoints,strict=True):
        a=r["area"]
        q,s,c=r["quest"],r["sequence"],r["cfc"]
        assert (q,s,c)==(row["quest"],row["seq"],row["cfc"])
        steps=row["steps"]
        assert len(steps)==(3 if a else 2)
        for t in steps[:-1]:
            assert not (t["kills"] or t["interactions"]) and t["todos"]==[1] and t["type"]=="unresolved"
        assert steps[0]["seq"]==s
        if a:assert a["stage"]==s+1==steps[1]["seq"] and a["bit"]==1
        last=steps[-1]
        assert last["type"] in ("unresolved","talk","report") and last["todos"]==[1] and not last["kills"]
        assert last["seq"]==(255 if last["type"]=="report" else s+2)
        out.append(dict(quest=q,stage=s,cfc=c,content=r["content"],zone=r["instanceZone"],
                        slot=r["listener"]["slot"],area=a and a["territory"],areaSlot=a and a["listener"]["slot"],
                        zero=bool(a and a["needsSeqZero"]),after=last["seq"],afterType=last["type"]))
    assert len(out)==73 and len({(r["quest"],r["stage"]) for r in out})==73
    return out


def create_patch(rows):
    def render(v):
        return json.dumps(v,ensure_ascii=False)
    fields="cfc content zone slot area areaSlot zero after afterType".split()
    entries=['        [(%s,%s)]=new(%s),'%(r["quest"],r["stage"],",".join(render(r[k]) for k in fields)) for r in rows]
    text=(HERE/"StoryDuty.cs.in").read_text(encoding="utf8")
    assert text.count("{{ROWS}}")==1
    body=text.replace("{{ROWS}}","\n".join(entries)).rstrip().splitlines()
    path="src/Reimagined.Runs/StoryDuty.cs"
    blocks=[f"diff --git a/{path} b/{path}","new file mode 100644","--- /dev/null","+++ b/"+path,
            f"@@ -0,0 +1,{len(body)} @@",*["+"+s for s in body]]
    patch=HERE/"duty-service.patch"
    patch.write_text("\n".join(blocks)+"\n",encoding="utf8",newline="\n")
    return patch


def main():
    rows=bindings()
    patch=create_patch(rows)
    def setup(tree):
        assert extract(tree)==read(HERE/"scope.json")
        (tree/"bindings.json").write_text(json.dumps(rows),encoding="utf8")
        shutil.copyfile(HAND/"duty-finish/Fixture.cs.in",tree/"src/Reimagined.Runs/IsolatedDutyFixture.cs")
    result=driver.replay(HERE,BASE,[patch],setup,["data/jobs",driver.BOOK/"quest-exp.json"])
    assert result["won"]==73 and result["returned"]==71 and result["after"]==Counter(r["afterType"] for r in rows)
    assert result["checkpoints"]==71 and result["expired"]==71
    details=dict(base=BASE,registered=False,live=False,synthetic=True,realWins=0,result=result,
                 book=read(HAND/"multi-talk-audit/verified.json")["fullDigest"])
    (HERE/"verified.json").write_text(json.dumps(details,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    print({k:v for k,v in result.items() if k!="paths"})


if __name__=="__main__":
    main()
