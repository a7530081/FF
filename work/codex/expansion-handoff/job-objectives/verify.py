"""Compare raw TC EXD, Lua 5.1 target predicates and the previous proposal's unresolved objectives."""
from collections import Counter,defaultdict
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
sys.path[:0]=[str(ROOT/"work/codex/sb-base/tools"),str(ROOT/"tools/story")]
from routes import scan,EXD,Exh,load_page,read_col
from luab_decode import decode_ins,iter_protos,parse

def j(data):
    return json.dumps(data,ensure_ascii=False,indent=1)+"\n"

def rows(sheet,ids,cols):
    h=Exh(sheet)
    return {i:[read_col(h,raw,c) for c in cols] for start,_ in h.pages
            for i,_,_,_,raw in load_page(sheet,start)[3] if i in ids}

def bindings(fn,params):
    code=[decode_ins(x) for x in fn.code]
    def key(i):
        return fn.consts[code[i][3]-256]
    def jump(i):
        assert code[i][0]=="JMP"
        return i+1+code[i][2]
    assert [key(i) for i in (0,2,5)]==["GetQuestId","GetQuestSequence","GetBaseId"]
    assert code[0][:3]==("SELF",4,0) and code[1]==("CALL",4,2,2) and code[2][:3]==("SELF",5,1)
    assert code[3:5]==[("MOVE",7,4,0),("CALL",5,3,2)] and code[5][:3]==("SELF",6,2) and code[6]==("CALL",6,2,2)
    assert code[-3:]==[("LOADBOOL",7,0,0),("RETURN",7,2,0),("RETURN",0,1,0)]
    seq=None
    actor=None
    for i,(op,a,b,c) in enumerate(code):
        if op!="GETTABLE" or b!=0 or c<256:
            continue
        name=key(i)
        if re.fullmatch(r"SEQ_\d+",name):
            seq=i
        if re.fullmatch(r"(?:ACTOR|EOBJECT)\d+",name):
            actor=i
        if name!="ACTION0":
            continue
        assert seq is not None and actor is not None and seq<actor<i
        assert code[seq][:3]==("GETTABLE",7,0) and code[seq+1]==("EQ",0,5,7)
        assert code[actor][:3]==("GETTABLE",7,0) and code[actor+1]==("EQ",0,6,7)
        if code[i-2][:3]==("SELF",7,0):
            assert i==actor+5 and key(i-2)=="CheckAction" and code[i-1]==("MOVE",9,3,0)
            assert a==10 and code[i+1:i+3]==[("CALL",7,4,2),("TEST",7,0,0)]
            fail=i+3
            method="CheckAction"
        else:
            assert i==actor+3 and a==7 and code[i+1]==("EQ",0,3,7)
            fail=i+2
            method="exact"
        assert jump(fail)==len(code)-3
        flag=fail+1
        assert code[flag][:3]==("SELF",7,1) and key(flag)=="GetQuestBitFlag8" and code[flag+1]==("MOVE",9,4,0)
        load=code[flag+2]
        assert load[0:2]==("LOADK",10)
        bit=fn.consts[load[2]]
        assert type(bit) is int and 1<=bit<=8
        assert code[flag+3]==("CALL",7,4,2) and code[flag+4][:3]==("EQ",1,7) and key(flag+4) is False
        assert jump(flag+5)==flag+7
        assert code[flag+6:flag+9]==[("LOADBOOL",7,0,1),("LOADBOOL",7,1,0),("RETURN",7,2,0)]
        assert jump(seq+2)>flag+8 and jump(actor+2)>flag+8
        yield int(key(seq)[4:]),method,dict(symbol=key(actor),base=params[key(actor)],bit=bit,
            sequencePC=seq,targetPC=actor,actionPC=i,flagPC=flag,returnPC=flag+8)

def add(name,data):
    lines=data.splitlines()
    return f"diff --git a/{name} b/{name}\nnew file mode 100644\n--- /dev/null\n+++ b/{name}\n@@ -0,0 +1,{len(lines)} @@\n"+"".join("+"+s+"\n" for s in lines)

def main():
    git=lambda *args,cwd=ROOT:subprocess.check_output(["git",*map(str,args)],cwd=cwd)
    base=git("rev-parse","origin/main").decode().strip()
    patch=(HERE.parent/"job-quests/job-quests.patch").read_text("utf8")
    definitions=json.loads("\n".join(line[1:] for line in patch.splitlines() if line.startswith("+") and not line.startswith("+++")))["quests"]
    by_id={q["questId"]:q for q in definitions}
    scope=sum(s["type"]=="unresolved" for q in definitions for s in q["steps"])
    assert len(by_id)==153 and scope==325
    schema=json.loads((EXD.parents[2]/"FFXIV_TW73_R10_2026-12-10/legacy/r6/catalog/schema/Quest.json").read_bytes())
    assert schema["header_sha256"]==hashlib.sha256((EXD/"Quest.exh").read_bytes()).hexdigest()
    col={x["name"]:x["original_index"] for x in schema["fields"]}
    assert [col[n] for n in ("QuestListenerParams[0].ActorSpawnSeq","QuestListenerParams[0].Listener",
          "TodoParams[0].ToDoCompleteSeq","TodoParams[0].ToDoQty")]==[150,278,1174,1198]
    native=rows("Quest",by_id,[1]+list(range(50,150))+list(range(150,214))+list(range(278,342))+list(range(1174,1222)))
    actions=dict(scan("Action",[0]))
    stages=[]
    for q,definition in by_id.items():
        scene=json.loads((ROOT/f"data/story/scenes/{q}.json").read_bytes())
        src=scene["source"]
        raw=(ROOT.parent/"nj4h96"/src["raw"]).read_bytes()
        assert scene["nativeId"]==native[q][0] and any(p.endswith("/"+native[q][0].lower()+".luab") for p in src["gamePath"].split("|"))
        root=parse(raw)
        quest_class=native[q][0].rsplit("_",1)[0]
        assert any(quest_class in proto.consts for proto in iter_protos(root))
        registered=[]
        for parent in iter_protos(root):
            for pc,word in enumerate(parent.code[1:],1):
                op,tab,key,reg=decode_ins(word)
                if op=="SETTABLE" and key>=256 and parent.consts[key-256]=="IsActionTarget":
                    closure,a,k,_=decode_ins(parent.code[pc-1])
                    assert closure=="CLOSURE" and reg==a
                    registered.append((parent.protos[k],parent.path,pc))
        if not registered:continue
        assert len(registered)==1
        fn,parent,registerpc=registered[0]
        v=native[q]
        params=dict(zip(v[1:51],v[51:101]))
        full=json.loads((ROOT/f"data/story/quests/quests/{q}.json").read_bytes())
        groups=defaultdict(list)
        for seq,method,t in bindings(fn,params):
            groups[(seq,method)].append(t)
        for (seq,method),targets in groups.items():
            step,=[s for s in definition["steps"] if s["seq"]==seq]
            assert step["type"]=="unresolved" and len(step["todos"])==1
            todo=step["todos"][0]
            idx=todo["index"]
            assert v[229+idx]==seq and v[253+idx]==todo["qty"]==len(targets)
            assert len({t["bit"] for t in targets})==len(targets)
            aid=params["ACTION0"]
            action_name=actions[aid][0]
            assert action_name in todo["text"]
            projected,=[t for t in full["objectives"]["todos"] if t["index"]==idx]
            assert projected["completesSeq"]==seq and projected["qty"]==len(targets)
            for target in targets:
                listeners=[i for i in range(64) if v[101+i]==seq and v[165+i]==target["base"]]
                assert listeners
                target["listenerSlots"]=listeners
            stages.append(dict(quest=q,job=definition["job"],sequence=seq,action=aid,actionName=action_name,
                               check=method,targets=targets,qty=todo["qty"],todoIndex=idx,text=todo["text"],
                               gamePath=src["gamePath"],sha256=hashlib.sha256(raw).hexdigest(),
                               predicate=fn.path,registrationPC=registerpc,parent=parent))
    output=HERE/"evidence.json"
    output.write_text(j(stages),encoding="utf8")
    catalog=[{k:s[k] for k in ("quest","sequence","action","check")}|
             {"targets":[{k:t[k] for k in ("base","bit")} for t in s["targets"]]} for s in stages]
    proposal=HERE/"action-objectives.patch"
    proposal.write_text(add("job_objective.py",(HERE/"rule.py").read_text("utf-8-sig"))+add("job-objectives.json",j(catalog)),encoding="utf8",newline="\n")
    with tempfile.TemporaryDirectory(dir=HERE) as td:
        tree=Path(td)/"copy";git("clone","--quiet","--local","--shared","--no-checkout",ROOT,tree)
        git("read-tree",base,cwd=tree);git("apply","--cached","--check",proposal,cwd=tree);git("apply","--cached",proposal,cwd=tree)
        for n in ("job_objective.py","job-objectives.json"):
            (tree/n).write_bytes(git("show",":"+n,cwd=tree))
        sys.path.insert(0,str(tree))
        from job_objective import record
        data=json.loads((tree/"job-objectives.json").read_bytes())
        for s in stages:
            q,seq,action=s["quest"],s["sequence"],s["action"]
            for reverse in (False,True):
                flags=frozenset()
                for i,t in enumerate(s["targets"][::-1] if reverse else s["targets"]):
                    opts=dict(enabled=True,resolved_effect=True,check_action_match=(action,action,True))
                    args=(data,q,seq,t["base"],action,flags)
                    assert record(*args,**(opts|{"enabled":False})) is None
                    assert record(*args,**(opts|{"resolved_effect":False})) is None
                    assert record(data,q,seq,-1,action,flags,**opts) is None
                    assert record(data,-1,seq,t["base"],action,flags,**opts) is None
                    assert record(data,q,-1,t["base"],action,flags,**opts) is None
                    assert record(data,q,seq,t["base"],-1,flags,**(opts|{"check_action_match":None})) is None
                    after,complete=record(*args,**opts)
                    assert after-flags=={t["bit"]} and complete==(i+1==s["qty"])
                    flags=after
                    assert record(data,q,seq,t["base"],action,flags,**opts) is None
    report=dict(base=base,questScope=len(by_id),unresolvedInput=scope,proposedStages=len(stages),
                quests=len({r["quest"] for r in stages}),targetBranches=sum(s["qty"] for s in stages),
                byJob=dict(Counter(s["job"] for s in stages)),byCheck=dict(Counter(s["check"] for s in stages)),
                remaining=scope-len(stages),runs=2*len(stages))
    (HERE/"verified.json").write_text(j(report),encoding="utf8")
    print(report)

if __name__=="__main__":
    main()
