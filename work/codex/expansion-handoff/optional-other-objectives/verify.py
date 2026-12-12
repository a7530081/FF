"""Replay only this package in a disposable checkout. No client, saved state or listener."""
from collections import Counter
from dataclasses import replace
import importlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.dont_write_bytecode=True
from scan_other import collect,HERE


def add(name,s):
    lines=s.rstrip("\r\n").splitlines()
    return (f"diff --git a/{name} b/{name}\nnew file mode 100644\n--- /dev/null\n+++ b/{name}\n@@ -0,0 +1,{len(lines)} @@\n"
            +"".join("+"+line+"\n" for line in lines))


def main():
    cat,src=collect()
    files={"__init__.py":"from .display import Snapshot, display","display.py":(HERE/"display.py").read_text("utf-8-sig"),
           "rows.json":json.dumps(cat,separators=(",",":"))}
    patch=HERE/"display.patch"
    patch.write_text("".join(add("tools/optional_other_objectives/"+k,v) for k,v in files.items()),encoding="utf8",newline="\n")
    tests=Counter()
    with TemporaryDirectory(dir=HERE) as td:
        tree=Path(td);subprocess.run(["git","init","-q"],cwd=tree,check=True)
        for opts in (["--check"],[]):subprocess.run(["git","apply",*opts,str(patch)],cwd=tree,check=True)
        sys.path.insert(0,str(tree/"tools"))
        pkg=importlib.import_module("optional_other_objectives")
        for q,arms in cat.items():
            for i,r in arms.items():
                kind=r["kind"]
                snap=pkg.Snapshot("actor",q,1,{},7)
                def test(expected,s=snap,idx=i,owner="actor",quest=q,sequence=1,enabled=True):
                    assert pkg.display(owner,quest,sequence,idx,s,enabled=enabled)==expected
                    tests[kind]+=1
                for kwargs in (dict(enabled=False),dict(idx=25),dict(owner="other"),dict(quest=-1),dict(sequence=2),dict(idx=True)):
                    test(None,**kwargs)
                if kind=="always-zero-pair":
                    assert i in (0,1)
                    test((0,0),replace(snap,seq_zero=None));test((0,0),replace(snap,sequence=255),sequence=255)
                    test(None,idx=2);continue
                test((0,0),replace(snap,sequence=7),sequence=7);test(None,replace(snap,seq_zero=None))
                test(None)
                if kind=="threshold":
                    for ah in range(16):
                        test((ah,r["below"] if ah<r["threshold"] else 0),replace(snap,counters={"AH":ah}))
                    for bad in (-1,16,True):test(None,replace(snap,counters={"AH":bad}))
                elif kind=="counter-gate":
                    for low in range(16):
                        for v in range(16):
                            test((0 if low==0 else v,1),replace(snap,counters={"AL":low,r["field"]:v}))
                    for bad in (-1,16,True):test(None,replace(snap,counters={"AL":bad,r["field"]:2}))
                elif kind=="daily-supply":
                    for first in (0,15,255,65535):
                        for tail in ((),(0,),(2,),(2,3)):
                            test((first,*tail),replace(snap,counters={"UI16A":first},daily_supply_returns=tail))
                    for bad in (None,[],(True,)):
                        test(None,replace(snap,counters={"UI16A":0},daily_supply_returns=bad))
                    test(None,replace(snap,counters={"UI16A":65536},daily_supply_returns=()))
                elif kind=="custom-count":
                    for cur,total in ((0,0),(1,1),(0,4),(3,9),(12,5)):
                        test((cur,0 if cur==total else total),replace(snap,custom_counts=(cur,total)))
                    for bad in (None,(1,),(True,1),(0,-1)):
                        test(None,replace(snap,custom_counts=bad))
    report=dict(quests=len(src),indices=sum(map(len,cat.values())),cases=tests,
                indicesByRule=Counter(v["kind"] for a in cat.values() for v in a.values()),
                requiresAuthoritativeHost=[67105,70917])
    for filename,data in [("sources.json",src),("verified.json",report)]:
        (HERE/filename).write_text(json.dumps(data,ensure_ascii=False,indent=1)+"\n","utf8")
    print(report)


if __name__=="__main__":main()

