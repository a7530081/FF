"""Statically resolve the prompt and the first result branch without evaluating native code."""
from collections import Counter
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0]=[str(ROOT/"work/codex/sb-base/tools"),str(ROOT/"tools/story")]
from routes import scan
from luab_decode import decode_ins, iter_protos, parse

def json_text(obj):
    return json.dumps(obj, ensure_ascii=False, indent=1)+"\n"

def read(path):
    return json.loads(path.read_bytes())

def registration(root, fn):
    parent=next(p for p in iter_protos(root) if fn in p.protos)
    idx=parent.protos.index(fn)
    sites=[i for i,w in enumerate(parent.code) if decode_ins(w)[:3]==("CLOSURE",1,idx)]
    assert len(sites)==1
    pc=sites[0]+1
    op,tab,key,reg=decode_ins(parent.code[pc])
    assert (op,tab,reg)==("SETTABLE",0,1) and key>=256
    name=parent.consts[key-256]
    assert re.fullmatch(r"OnScene\d{5}",name)
    return int(name[7:]),name,parent.path,pc

def trace(fn, code, pc, answer_register):
    """Walk only straight-line bytecode and unconditional jumps following the known boolean test."""
    seen=set()
    methods=[]
    unchanged=True
    while pc not in seen:
        seen.add(pc)
        op,a,b,c=code[pc]
        if op=="RETURN":
            return dict(calls=methods,returnPC=pc,returnRegister=a,returnCount=b-1,
                        returnsPromptAnswer=b==2 and a==answer_register and unchanged)
        if op=="JMP":
            pc+=b+1
            continue
        assert op in {"SELF","MOVE","GETTABLE","LOADBOOL","LOADK","CALL"}
        if op=="SELF":
            assert c>=256
            methods.append([pc,fn.consts[c-256]])
            assert any(decode_ins(w)[0:2]==("CALL",a) for w in fn.code[pc+1:pc+9])
        if op=="LOADBOOL":
            assert c==0
        if op=="CALL":
            assert c==1 or a>answer_register
        elif a==answer_register or (op=="SELF" and a+1==answer_register):
            unchanged=False
        pc+=1
    raise ValueError("cycle in result path")

def audit(row, native_params):
    q=row["quest"]
    scene_file=read(ROOT/f"data/story/scenes/{q}.json")
    src=scene_file["source"]
    raw=(ROOT.parent/"nj4h96"/src["raw"]).read_bytes()
    root=parse(raw)
    sites=[]
    for fn in iter_protos(root):
        for i,word in enumerate(fn.code):
            op,reg,owner,key=decode_ins(word)
            if op=="SELF" and key>=256 and fn.consts[key-256]=="YesNoQuestBattle":
                sites.append((fn,i,reg,owner))
    assert len(sites)==1
    fn,site,reg,owner=sites[0]
    assert owner==0 and len(raw)==src["bytes"]
    scene,handler,parent,assign=registration(root,fn)
    code=[decode_ins(w) for w in fn.code]
    op,slot,tab,key=code[site+1]
    assert (op,slot,tab)==("GETTABLE",reg+2,0) and key>=256
    symbol=fn.consts[key-256]
    assert symbol=="QUESTBATTLE0" and native_params[symbol]==row["content"]
    flags=[]
    call=site+2
    while code[call][0]=="LOADBOOL":
        op,a,b,c=code[call]
        assert a==reg+3+len(flags) and c==0 and b in (0,1)
        flags.append(bool(b))
        call+=1
    assert code[call]==("CALL",reg,3+len(flags),2)
    op,a,b,c=code[call+1]
    if op=="EQ":
        assert (a,b)==(0,reg) and c>=256 and fn.consts[c-256] is False
        yes,no=call+2,call+3
    else:
        assert (op,a,b,c)==("TEST",reg,0,0)
        yes,no=call+3,call+2
    assert code[call+2][0]=="JMP"
    yes_trace=trace(fn,code,yes,reg)
    no_trace=trace(fn,code,no,reg)
    yes_calls={s for _,s in yes_trace["calls"]}
    no_calls={s for _,s in no_trace["calls"]}
    assert "CancelEventScene" not in yes_calls
    if "CancelEventScene" in no_calls:
        no="cancel-scene"
    else:
        assert no_trace["returnsPromptAnswer"] and yes_trace["returnsPromptAnswer"]
        assert "FadeOut" in yes_calls and "FadeOut" not in no_calls
        no="return-false"
    evidence=dict(quest=q,scene=scene,content=row["content"],cfc=row["cfc"],
                  yes="continue-confirmed-branch",no=no,nativePath=src["gamePath"],sha256=hashlib.sha256(raw).hexdigest(),
                  parent=parent,registrationPC=assign,handler=handler,prototype=fn.path,
                  promptPC=site,callPC=call,testPC=call+1,symbol=symbol,flags=flags,
                  yesTrace=yes_trace,noTrace=no_trace)
    projected=[(s["scene"],s["handler"],step.get("args")) for s in scene_file["scenes"] for step in s["steps"] if step["kind"]=="yes_no_battle"]
    assert projected==[(scene,handler,[dict(define=symbol)]+flags)]
    return evidence

def add(name,data):
    lines=data.splitlines()
    return f"diff --git a/{name} b/{name}\nnew file mode 100644\n--- /dev/null\n+++ b/{name}\n@@ -0,0 +1,{len(lines)} @@\n"+"".join("+"+line+"\n" for line in lines)

def refuse(action):
    try:action()
    except ValueError:return
    raise AssertionError("invalid prompt accepted")

def main():
    bindings=read(HERE.parent/"director-families/bindings.json")
    # Native expansion column and the input identity are independent of current working route names.
    qs={r["quest"] for r in bindings}
    params={q:(v[0],dict(zip(v[1:51],v[51:]))) for q,v in scan("Quest",[2]+list(range(50,150))) if q in qs}
    assert {q for q,(version,_) in params.items() if version==0}=={70057,70058,70127}
    rows=[audit(r,params[r["quest"]][1]) for r in bindings if params[r["quest"]][0]>0]
    assert len(rows)==30==len({r["quest"] for r in rows})
    evidence=HERE/"evidence.json"
    evidence.write_text(json_text(rows),encoding="utf8")
    small=[{k:r[k] for k in ("quest","scene","content","yes","no")} for r in rows]
    patch=HERE/"solo-prompts.patch"
    patch.write_text(add("solo_prompts.py",(HERE/"prompts.py").read_text("utf-8-sig"))+
                     add("solo_prompts.json",json_text(small)),encoding="utf8",newline="\n")
    git=lambda *args,cwd=ROOT:subprocess.check_output(["git",*map(str,args)],cwd=cwd)
    base=git("rev-parse","origin/main").decode().strip()
    with tempfile.TemporaryDirectory(dir=HERE) as td:
        tree=Path(td)/"copy"
        git("clone","--quiet","--shared","--local","--no-checkout",ROOT,tree)
        git("read-tree",base,cwd=tree)
        git("apply","--cached","--check",patch,cwd=tree)
        git("apply","--cached",patch,cwd=tree)
        for name in ("solo_prompts.py","solo_prompts.json"):
            (tree/name).write_bytes(git("show",":"+name,cwd=tree))
        sys.path.insert(0,str(tree))
        from solo_prompts import prompt_branch
        catalog=read(tree/"solo_prompts.json")
        for row in rows:
            q,s,c=row["quest"],row["scene"],row["content"]
            assert prompt_branch(catalog,q,s,c,True,enabled=True)==row["yes"]
            assert prompt_branch(catalog,q,s,c,False,enabled=True)==row["no"]
            refuse(lambda:prompt_branch(catalog,q,s,c,True))
            for args in [(q,s,-1,True),(q,-1,c,True),(-1,s,c,True),(q,s,c,1),(q,s,c,None)]:
                refuse(lambda:prompt_branch(catalog,*args,enabled=True))
    result=dict(base=base,prompts=len(rows),choices=Counter(r["no"] for r in rows),positiveBranches=2*len(rows),
                negativeCases=6*len(rows),byExpansion=Counter(params[r["quest"]][0] for r in rows))
    (HERE/"verified.json").write_text(json_text(result),encoding="utf8")
    print(result)

if __name__=="__main__":
    main()
