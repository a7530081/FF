"""Extract only exact, statically verified objective branches. Never execute the original Lua."""
from pathlib import Path
from collections import Counter
import hashlib
import json
import os
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
CODEX=HERE.parents[1]
ROOT=CODEX.parents[1]
sys.path.insert(0,str(ROOT/"tools/story"))
from luab_decode import parse, iter_protos, decode_ins
sys.path.insert(0,str(CODEX/"systems/gold-saucer/activities"))
from native import read
assert any(name=="SEQ_OFFER" and value==0 for name,value in read("QuestSystemDefine",[0,1]).values())

def name(fn,r):
    return fn.consts[r-256] if 256<=r<256+len(fn.consts) else None

def attached(funcs):
    for fn in funcs.values():
        ops=list(map(decode_ins,fn.code))
        for a,b in zip(ops,ops[1:]):
            if (a[0]=="CLOSURE" and b[0]=="SETTABLE" and b[3]==a[1] and
                    name(fn,b[2])=="IsTodoChecked"):
                yield funcs[f"{fn.path}.{a[2]}"]

def inspect(fn):
    op=list(map(decode_ins,fn.code))
    if len(op)<11 or fn.nparams!=3:
        return {}
    if not (op[0][:3]==("SELF",3,0) and name(fn,op[0][3])=="GetQuestId"
            and op[1]==("CALL",3,2,2) and op[2][:3]==("SELF",4,1)
            and name(fn,op[2][3])=="GetQuestSequence" and op[3:5]==[("MOVE",6,3,0),("CALL",4,3,2)]
            and op[5][:3]==("GETTABLE",5,0) and name(fn,op[5][3])=="SEQ_0"
            and op[6:10]==[("EQ",0,4,5),("JMP",0,2,0),("LOADBOOL",5,0,0),("RETURN",5,2,0)]):
        return {}
    pc=10
    found={}
    while pc+3<len(op) and op[pc][:3]==("EQ",0,2) and op[pc+1][0]=="JMP":
        index=name(fn,op[pc][3])
        if type(index) is not int or index in found:
            break
        target=pc+2+op[pc+1][2]
        if not pc+3<target<len(op):
            break
        block=op[pc+2:target]
        if block[-1][0]=="JMP":
            block=block[:-1]
        if block==[("LOADBOOL",5,0,0),("RETURN",5,2,0)]:
            found[index]=(False,pc)
        elif (len(block)==8 and block[0][:3]==("SELF",5,1) and name(fn,block[0][3]) in ("GetQuestUI8AL","GetQuestUI8AH")
              and block[1:3]==[("MOVE",7,3,0),("CALL",5,3,2)] and block[3][:2]==("LE",1)
              and block[3][3]==5 and type(name(fn,block[3][2])) is int
              and block[4:]==[("JMP",0,1,0),("LOADBOOL",5,0,1),("LOADBOOL",5,1,0),("RETURN",5,2,0)]):
            found[index]=([name(fn,block[0][3]).removeprefix("GetQuestUI8"), name(fn,block[3][2])],pc)
        else:
            # Later arms can have distinct control flow; do not infer their semantics.
            break
        pc=target
    return found

scopes={"arr":{r["id"] for r in json.loads((CODEX/"arr-base/quest-status.json").read_bytes())}}
for tag in ("hw","sb","shb","ew","dt"):
    scopes[tag]={r["id"] for r in json.loads((CODEX/f"{tag}-base/quest-status.json").read_bytes()) if r["group"]=="main"}
table={}
evidence={}
counts={}
for version,ids in scopes.items():
    stats=Counter()
    for q in sorted(ids):
        path=ROOT/f"data/story/scenes/{q}.json"
        if not path.is_file():
            stats["missingScene"]+=1
            continue
        src=json.loads(path.read_bytes())["source"]["raw"]
        raw=(ROOT.parent/"nj4h96"/src).read_bytes()
        funcs={f.path:f for f in iter_protos(parse(raw))}
        hooks=list(attached(funcs))
        arms=inspect(hooks[0]) if len(hooks)==1 else {}
        if not arms:
            stats["noMatchedArm"]+=1
            continue
        stats["quests"]+=1
        stats["matchedArms"]+=len(arms)
        table[q]={i:v for i,(v,_) in arms.items()}
        evidence[q]=dict(raw=src,sha256=hashlib.sha256(raw).hexdigest(),function=hooks[0].path,
                         pcs={i:pc for i,(_,pc) in arms.items()})
    counts[version]=dict(stats)
assert len(set.union(*scopes.values()))==1258 and table[70058][5]==["AH",1] and table[70058][6]==["AL",1]
def serialize(obj):
    return json.dumps(obj,indent=1,ensure_ascii=False)
patch=HERE/"objectives.patch"
segments=[]
for name_,value in (("objective_checks.py",(HERE/"rule.py").read_text(encoding="utf8")),("checks.json",serialize(table))):
    p="tools/quest-objective-display/"+name_
    lines=value.splitlines()
    segments.extend([f"diff --git a/{p} b/{p}","new file mode 100644","--- /dev/null","+++ b/"+p,f"@@ -0,0 +1,{len(lines)} @@"]+
                    ["+"+line for line in lines])
patch.write_text("\n".join(segments)+"\n",encoding="utf8",newline="\n")
with TemporaryDirectory(dir=HERE) as tmp:
    subprocess.run(["git","apply","--no-index",str(patch)],cwd=tmp,check=True,env=os.environ|{"GIT_CEILING_DIRECTORIES":str(HERE)})
    sys.path.insert(0,str(Path(tmp)/"tools/quest-objective-display"))
    from objective_checks import checked
    tests=0
    for q,arms in table.items():
        for i,arm in arms.items():
            assert checked(q,1,i,{}) is None and checked(q,0,i,{},enabled=True,seq_zero=0) is False
            assert checked(q,1,9999,{},enabled=True) is None
            assert checked(q,1,i,{"AL":255,"AH":255},enabled=True) is None
            assert checked(q,7,i,{"AL":255,"AH":255},enabled=True,seq_zero=7) is False
            tests+=5
            if arm is False:
                assert checked(q,1,i,{},enabled=True,seq_zero=0) is False
                tests+=1
            else:
                f,n=arm
                for x in (0,n-1,n,n+1,255):
                    expected=(x>=n) if 0<=x<=255 else None
                    assert checked(q,1,i,{f:x},enabled=True,seq_zero=0) is expected
                    tests+=1
                assert checked(q,1,i,{f:True},enabled=True,seq_zero=0) is None
                tests+=1
out=dict(counts=counts,quests=len(table),arms=sum(map(len,table.values())),checks=tests,sources=evidence)
(HERE/"verified.json").write_text(serialize(out)+"\n",encoding="utf8")
print(counts, out["quests"],out["arms"],tests)
