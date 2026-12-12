"""Build and apply the disabled package in a fresh local directory, then exercise every evidenced index."""
from collections import Counter
from dataclasses import replace
from hashlib import sha256
import importlib
import json
import subprocess
import sys
from tempfile import TemporaryDirectory
from pathlib import Path

sys.dont_write_bytecode=True
from audit import collect,HERE,OLD


def add(name,source):
    lines=source.rstrip("\r\n").splitlines()
    return (f"diff --git a/{name} b/{name}\nnew file mode 100644\n--- /dev/null\n+++ b/{name}\n@@ -0,0 +1,{len(lines)} @@\n"+
            "".join("+"+s+"\n" for s in lines))


def main():
    slots,evidence=collect()
    path="tools/hw_optional_objectives/"
    files={"__init__.py":"from .display import Snapshot, display\n",
           "display.py":(HERE/"display.py").read_text("utf-8-sig"),
           "objective_args.py":(OLD/"rule.py").read_text("utf-8-sig"),
           "args.json":json.dumps(slots,separators=(",",":"))+"\n"}
    patch=HERE/"display.patch"
    patch.write_text("".join(add(path+n,t) for n,t in files.items()),encoding="utf8",newline="\n")
    checks=Counter()
    with TemporaryDirectory(dir=HERE) as td:
        tree=Path(td)
        subprocess.run(["git","init","-q"],cwd=tree,check=True)
        for args in (["--check"],[]):
            subprocess.run(["git","apply",*args,str(patch)],cwd=tree,check=True)
        sys.path.insert(0,str(tree/"tools"))
        pkg=importlib.import_module("hw_optional_objectives")
        for q,arms in slots.items():
            for index,expr in arms.items():
                fields={v for v in expr if type(v) is str}
                counts={}
                expected=[]
                for v in expr:
                    if type(v) is dict and "itemCount" in v:
                        counts[tuple(v["itemCount"])]=11;expected.append(11);checks["item-index"]+=1
                    elif type(v) is dict:
                        fields.update(v["packed"]);expected.append(3+16*3);checks["packed-index"]+=1
                    elif type(v) is str:
                        expected.append(3);checks["counter-value"]+=1
                    else:
                        expected.append(v)
                state={k:3 for k in fields}
                snap=pkg.Snapshot("character-a",q,7,state,23,counts)
                def probe(s=snap,owner="character-a",quest=q,seq=7,idx=index,enabled=True):
                    return pkg.display(owner,quest,seq,idx,s,enabled=enabled)
                assert probe()==tuple(expected) and probe()==tuple(expected)
                assert probe(replace(snap,sequence=23),seq=23)==(0,0)
                assert probe(enabled=False) is None and probe(replace(snap,seq_zero=None)) is None
                assert probe(replace(snap,seq_zero=True)) is None and probe(owner="character-b") is None
                assert probe(seq=6) is None and probe(quest=q+1) is None and probe(idx=-1) is None
                checks["supported-index"]+=1
                if fields:
                    assert probe(replace(snap,counters={})) is None
                    assert probe(replace(snap,counters={k:16 for k in fields})) is None
                    assert probe(replace(snap,counters={k:False for k in fields})) is None
                    assert probe(replace(snap,counters={k:0 for k in fields})) is not None
                if counts:
                    assert probe(replace(snap,item_counts={(sig[0],"different-filter",*sig[2:]):11 for sig in counts})) is None
                    assert probe(replace(snap,item_counts={})) is None
                    assert probe(replace(snap,item_counts={sig:False for sig in counts})) is None
                    wrong={tuple(0 if type(x) is bool else x for x in sig):11 for sig in counts}
                    assert probe(replace(snap,item_counts=wrong)) is None
                assert state=={k:3 for k in fields} and list(counts.values())==([11] if counts else [])
        for q,e in evidence.items():
            for k,arm in e.get("arms",{}).items():
                if "open" not in arm:continue
                assert pkg.display("a",q,1,k,pkg.Snapshot("a",q,1,{},1),enabled=True) is None
                checks["open-index"]+=1
    report=dict(scope=len(evidence),quests=len(slots),registeredAndDigestMatched=sum("instructionSHA" in r for r in evidence.values()),
                indexChecks=checks,status=Counter(e["status"] for e in evidence.values()),
                unknownTail=sum("unmatchedTailPC" in e for e in evidence.values()),
                openReasons=Counter(v["open"] for e in evidence.values() for v in e.get("arms",{}).values() if "open" in v),
                sharedRuleSha256=sha256((OLD/"rule.py").read_bytes()).hexdigest())
    for name,obj in [("sources.json",evidence),("verified.json",report)]:
        (HERE/name).write_text(json.dumps(obj,ensure_ascii=False,indent=1)+"\n","utf8")
    print(report)


if __name__=="__main__":main()

