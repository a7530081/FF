"""Apply this disabled proposal to an isolated local Git index and replay all discovered native contracts."""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from audit import BASE,HERE,ROOT,build,j

def main():
    doc=build()
    git=lambda *args,cwd=ROOT:subprocess.check_output(["git",*map(str,args)],cwd=cwd)
    completed=0
    partial=0
    cases=Counter()
    with tempfile.TemporaryDirectory(dir=HERE) as td:
        tree=Path(td)/"copy"
        git("clone","--quiet","--local","--shared","--no-checkout",ROOT,tree)
        git("read-tree",BASE,cwd=tree)
        patch=HERE/"items.patch"
        git("apply","--cached","--check",patch,cwd=tree)
        git("apply","--cached",patch,cwd=tree)
        for n in ("job_items.py","job-items.json"):
            (tree/n).write_bytes(git("show",":"+n,cwd=tree))
        sys.path.insert(0,str(tree))
        from job_items import finish,inspect
        data=json.loads((tree/"job-items.json").read_bytes())
        for stage in data:
            q,seq,mode=stage["quest"],stage["seq"],stage["mode"]
            for node in stage["nodes"]:
                target=node["target"]
                offer=dict(node["items"]); bag=offer.copy(); flags=frozenset(); credit=frozenset()
                args=(data,q,seq,target,offer,bag,flags)
                assert inspect(*args) is None and inspect(*args,enabled=True)==mode
                assert inspect(data,q,seq,target,{},bag,flags,enabled=True) is None
                assert inspect(data,q,seq,target,offer,{},flags,enabled=True) is None
                assert inspect(data,q,seq,-1,offer,bag,flags,enabled=True) is None
                assert inspect(data,q,-1,target,offer,bag,flags,enabled=True) is None
                assert inspect(data,-1,seq,target,offer,bag,flags,enabled=True) is None
                broken=offer.copy();first=next(iter(offer));broken[first]-=1
                assert inspect(data,q,seq,target,broken,bag,flags,enabled=True) is None
                poor=bag.copy();poor[first]-=1
                assert inspect(data,q,seq,target,offer,poor,flags,enabled=True) is None
                if node["bit"] is not None:
                    assert inspect(data,q,seq,target,offer,bag,{node["bit"]},enabled=True) is None
                assert finish(*args,credit,enabled=True) is None
                after=finish(*args,credit,enabled=True,confirmed=True)
                if mode=="use-guard-only":
                    assert after is None
                else:
                    assert after=={(q,seq)} and finish(*args,after,enabled=True,confirmed=True) is None
                assert not credit and bag==offer
                cases[mode]+=1
            if mode=="use-guard-only":partial+=1
            else:completed+=1
        # One shown item remains valid across distinct NPCs and stages; completion keys stay stage-specific.
        sequence=sorted((s for s in data if s["quest"]==68757),key=lambda s:s["seq"])
        assert [s["seq"] for s in sequence]==[2,3,4,5]
        holding={2002579:1};credit=frozenset()
        for s in sequence:
            n,=s["nodes"]
            credit=finish(data,68757,s["seq"],n["target"],dict(n["items"]),holding,(),credit,enabled=True,confirmed=True)
            assert credit is not None and holding=={2002579:1}
        assert len(credit)==4
    out=dict(base=BASE,numericStages=len(data),stageCredit=completed,guardOnly=partial,
             remainingFullyOpenOrPartial=305-completed,dispositions=Counter(s["mode"] for s in data),
             questCount=len({s["quest"] for s in data}),targetContracts=dict(cases),
             rawItemSlots=sum(len(n["items"]) for s in data for n in s["nodes"]),repeatShow=4)
    (HERE/"verified.json").write_text(j(out),encoding="utf8")
    print(out)
if __name__=="__main__":main()
