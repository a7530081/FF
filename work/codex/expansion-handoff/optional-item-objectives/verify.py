from collections import Counter
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import importlib.util
import json
import subprocess
import sys
from verify_source import audit,HERE,old

def patchfile(path,content):
    lines=content.rstrip("\r\n").splitlines()
    return (f"diff --git a/{path} b/{path}\nnew file mode 100644\n--- /dev/null\n+++ b/{path}\n@@ -0,0 +1,{len(lines)} @@\n"+
            "".join("+"+l+"\n" for l in lines))

def operands(f,body,defs,count):
    """Evaluate only the straight-line item arm; capture the actual host query and returned registers."""
    regs={};observed=[]
    for op,a,b,c in body:
        if op=="SELF":
            assert b==1 and f.consts[c-256]=="GetNumOfItems";regs[a]="GetNumOfItems";regs[a+1]="character"
        elif op=="GETTABLE":
            assert b==0 and c>=256;name=f.consts[c-256]
            regs[a]=name if name.startswith("NUM_OF_ITEMS_FILTER_") else defs[name]["value"]
        elif op=="LOADBOOL":
            assert c==0;regs[a]=bool(b)
        elif op=="LOADK":regs[a]=f.consts[b]
        elif op=="CALL":
            assert c==2 and regs[a]=="GetNumOfItems" and regs[a+1]=="character"
            observed.append(tuple(regs[k] for k in range(a+2,a+b)))
            regs[a]=count
        elif op=="RETURN":
            assert len(observed)==1
            return observed[0],tuple(regs[k] for k in range(a,a+b-1))
        else:raise AssertionError(op)
    raise AssertionError("no native return")

def strict(left,right):
    return type(left) is type(right) and len(left)==len(right) and all(type(x) is type(y) and x==y for x,y in zip(left,right))

def main():
    bindings,evidence=audit()
    path="tools/optional_item_objectives/"
    patch=HERE/"display.patch"
    patch.write_text(patchfile(path+"display.py",(HERE/"display.py").read_text("utf8"))+patchfile(path+"bindings.json",json.dumps(bindings,separators=(",",":"))),encoding="utf8",newline="\n")
    ver=Counter();arity=Counter();filters=Counter();checks=Counter()
    with TemporaryDirectory(dir=HERE) as temp:
        tree=Path(temp)
        subprocess.run(["git","init","--quiet"],cwd=tree,check=True)
        for options in (["--check"],[]):subprocess.run(["git","apply",*options,patch],cwd=tree,check=True)
        spec=importlib.util.spec_from_file_location("optional_item_preview",tree/path/"display.py")
        pkg=importlib.util.module_from_spec(spec);spec.loader.exec_module(pkg)
        for q,ev in evidence.items():
            scene=old.hw.read(old.ROOT/f"data/story/scenes/{q}.json")
            raw=(old.ROOT.parent/"nj4h96"/scene["source"]["raw"]).read_bytes()
            f,=old.hw.registered({fn.path:fn for fn in old.hw.iter_protos(old.parse(raw))},"GetTodoArgs")
            arms={i:block for i,_,block in old.groups(f,11)}
            for idx,proof in ev["arms"].items():
                if "open" in proof:continue
                a=bindings[q][idx];sig=tuple(a["signature"]);slot=proof["todoCompleteSeq"]
                zero=1 if slot==0 else 0
                for quantity in (0,1,19,500):
                    native_sig,native_output=operands(f,arms[idx],scene["defines"],quantity)
                    assert strict(sig,native_sig)
                    item=pkg.Quantity("fixture-a",sig,quantity)
                    snap=pkg.Snapshot("fixture-a",q,slot,idx,zero,item)
                    def show(s=snap,owner="fixture-a",quest=q,stage=slot,index=idx,enabled=True):
                        return pkg.display(owner,quest,stage,index,s,enabled=enabled)
                    actual=show()
                    assert strict(actual,native_output) and strict(actual,show())
                    checks["nativeCompared"]+=1
                guarded=replace(snap,sequence=zero,quantity=None)
                assert strict(show(guarded,stage=zero),(0,0))
                assert show(enabled=False) is None and show(replace(snap,seq_zero=None)) is None
                assert show(owner="other") is None and show(index=idx+1) is None and show(quest=q+1) is None
                assert show(replace(snap,quantity=None)) is None and show(replace(snap,quantity=replace(item,character="other"))) is None
                for value in (True,-1):assert show(replace(snap,quantity=replace(item,count=value))) is None
                for pos,current in enumerate(sig):
                    for wrong in ([not current,int(current)] if type(current) is bool else [current+1] if type(current) is int else ["unknown-filter"]):
                        changed=list(sig);changed[pos]=wrong
                        assert show(replace(snap,quantity=replace(item,signature=tuple(changed)))) is None
                        checks["wrongOperandRejected"]+=1
                for changed in (sig[:-1],sig+(0,)):
                    assert show(replace(snap,quantity=replace(item,signature=changed))) is None
                ver[ev["version"]]+=1;arity[len(actual)]+=1;filters[sig[1]]+=1
    open_rows=[(q,i,p["open"]) for q,e in evidence.items() for i,p in e["arms"].items() if "open" in p]
    report=dict(scope=213,quests=len(evidence),supported=sum(ver.values()),open=open_rows,versions=ver,arity=arity,
                filters=filters,checks=checks,uniqueItems=len({v["signature"][0] for a in bindings.values() for v in a.values()}))
    for name,data in [("sources.json",evidence),("verified.json",report)]:
        (HERE/name).write_text(json.dumps(data,ensure_ascii=False,indent=1)+"\n",encoding="utf8")
    print(report)
if __name__=="__main__":main()
