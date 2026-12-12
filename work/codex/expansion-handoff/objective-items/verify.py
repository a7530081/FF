"""Identify the actual remaining checked arms, then replay them AND the distinct item-display arms."""
from pathlib import Path
from collections import Counter,defaultdict
from tempfile import TemporaryDirectory
import importlib.util,json,subprocess,sys,hashlib
HERE=Path(__file__).resolve().parent
HAND=HERE.parent;ROOT=HAND.parents[2]
sys.path.insert(0,str(ROOT/"tools/story"))
from luab_decode import parse,iter_protos,decode_ins
def read(p):return json.loads(p.read_bytes())
def compact(name,data):
    p="tools/quest-objective-items/"+name;lines=data.splitlines()
    return f"diff --git a/{p} b/{p}\nnew file mode 100644\n--- /dev/null\n+++ b/{p}\n@@ -0,0 +1,{len(lines)} @@\n"+"".join("+"+l+"\n" for l in lines)
before=read(HAND/"objective-args/sources.json")
patches=[HAND/"objective-display/objectives.patch",HAND/"r10-roundcheck/objective-counters/additional-checks.patch",HAND/"objective-args/args.patch"]
def apply(tree,patch):subprocess.run(["git","apply",patch],cwd=tree,check=True)
with TemporaryDirectory(dir=HERE) as td:
    tree=Path(td);subprocess.run(["git","init","-q"],cwd=tree,check=True)
    for p in patches:apply(tree,p)
    checks=read(tree/"tools/quest-objective-display/checks.json")
    display=read(tree/"tools/quest-objective-args/args.json")
    known={(q,k) for q,r in checks.items() for k in r}
    all_arms={(q,k) for q,r in display.items() for k in r}
    missing=all_arms-known
    inventory={(q,k) for q,r in display.items() for k,pair in r.items() if type(pair[0]) is dict and "itemCount" in pair[0]}
    assert (len(known),len(all_arms),len(missing),len(inventory))==(5449,5480,31,31) and not inventory&missing
    special=defaultdict(dict);audit=[]
    for q in sorted({q for q,k in missing|inventory},key=int):
        src=before[q];raw=(ROOT.parent/"nj4h96"/src["raw"]).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==src["sha256"]
        funcs={f.path:f for f in iter_protos(parse(raw))}
        fn=funcs[src["checkedProto"]];ops=list(map(decode_ins,fn.code));argsfn=funcs[src["proto"]]
        def sym(k):return fn.consts[k-256]
        assert (ops[5][:3],sym(ops[5][3]),ops[6:10])==( ("GETTABLE",5,0),"SEQ_0",[("EQ",0,4,5),("JMP",0,2,0),("LOADBOOL",5,0,0),("RETURN",5,2,0)])
        for qq,k in sorted(missing|inventory,key=lambda v:(int(v[0]),int(v[1]))):
            if q!=qq:continue
            row=src["arms"][k];pc=row["checkedPc"];apc=row["pc"]
            assert ops[pc][:3]==("EQ",0,2) and sym(ops[pc][3])==int(k) and ops[pc+1][0]=="JMP"
            body=ops[pc+2:pc+2+ops[pc+1][2]]
            if body[-1][0]=="JMP":body=body[:-1]
            if (q,k) in missing:
                if len(body)==5:
                    assert body[0][:3]==("SELF",5,1) and sym(body[0][3])=="GetQuestBitFlag8"
                    assert body[1]==("MOVE",7,3,0) and body[2][:2]==("LOADK",8)
                    bit=fn.consts[body[2][2]];assert type(bit) is int and 1<=bit<=8
                    assert body[3:]==[("TAILCALL",5,4,0),("RETURN",5,0,0)]
                    rule=["bit",bit]
                else:
                    assert len(body)==13
                    for pos,reg,method in [(0,5,"GetQuestUI8AL"),(3,6,"GetQuestUI8BH")]:
                        assert body[pos][:3]==("SELF",reg,1) and sym(body[pos][3])==method
                        assert body[pos+1:pos+3]==[("MOVE",reg+2,3,0),("CALL",reg,3,2)]
                    assert body[6][:3]==("MUL",6,6) and sym(body[6][3])==16 and body[7]==("ADD",5,5,6)
                    assert body[8][:2]==("LE",1) and body[8][3]==5
                    threshold=sym(body[8][2]);assert type(threshold) is int
                    assert body[9:]==[("JMP",0,1,0),("LOADBOOL",5,0,1),("LOADBOOL",5,1,0),("RETURN",5,2,0)]
                    rule=["packed-at-least",threshold]
                special[q][k]=rule
            else:
                rule=checks[q][k]
                if rule is False:assert body==[("LOADBOOL",5,0,0),("RETURN",5,2,0)]
                else:
                    assert rule==["AL",1] and sym(body[0][3])=="GetQuestUI8AL" and sym(body[3][2])==1
                    assert body==[("SELF",5,1,body[0][3]),("MOVE",7,3,0),("CALL",5,3,2),("LE",1,body[3][2],5),
                                  ("JMP",0,1,0),("LOADBOOL",5,0,1),("LOADBOOL",5,1,0),("RETURN",5,2,0)]
                aops=list(map(decode_ins,argsfn.code))
                assert argsfn.consts[aops[apc+2][3]-256]=="GetNumOfItems"
            audit.append(dict(quest=int(q),objective=int(k),raw=src["raw"],sha256=src["sha256"],checkedProto=fn.path,
                       checkedPc=pc,checkedRule=rule,displayProto=argsfn.path,displayPc=apc,pair=display[q][k]))
    patch=HERE/"paired.patch"
    patch.write_text(compact("paired_objective.py",(HERE/"rule.py").read_text("utf8"))+compact("special.json",json.dumps(special,separators=(",",":"))),encoding="utf8",newline="\n")
    apply(tree,patch)
    for n in ("quest-objective-display","quest-objective-args","quest-objective-items"):sys.path.insert(0,str(tree/"tools"/n))
    from paired_objective import Snapshot,paired_view
    for row in audit:
        q,k=row["quest"],row["objective"];rule=row["checkedRule"];first,last=row["pair"]
        def make(counters=None,flags=None,items=None,seq=1):
            return Snapshot(200,100,q,seq,counters or {},flags or {},items or {})
        def view(s,**kw):return paired_view(200,100,q,s.sequence,k,s,seq_zero=7,enabled=True,**kw)
        assert paired_view(200,100,q,1,k,make()) is None and paired_view(200,100,q,1,k,make(),enabled=True) is None
        assert view(make(seq=7))==(False,(0,0))
        for ch,t,quest,seq in [(201,100,q,1),(200,101,q,1),(200,100,q+1,1),(200,100,q,2)]:
            assert paired_view(ch,t,quest,seq,k,make(),seq_zero=7,enabled=True) is None
        native_state={"AL":3,"BH":4,"BL":5}
        if (str(q),str(k)) in missing:
            if rule[0]=="bit":
                bit=rule[1];expected=(native_state[first] if type(first) is str else first,last)
                for flag in [False,True]:
                    assert view(make(native_state,{bit:flag}))==(flag,expected)
                assert view(make(native_state,{}))==(None,expected)
                assert view(make(native_state,{bit:1}))==(None,expected)
                assert view(make(native_state,{bit+1:True}))==(None,expected)
            else:
                for value in [0,rule[1]-1,rule[1],16,255]:
                    s=make({"AL":value%16,"BH":value//16})
                    assert view(s)==(value>=rule[1],(value if type(first) is dict else first,last))
                bad=view(make({"AL":0,"BH":16}))
                assert bad is None or bad[0] is None
        else:
            sig=tuple(first["itemCount"])
            for counter,count in [(0,0),(0,8),(1,0),(1,8)]:
                checked=counter>=1 if rule else False
                counts={sig:count};snapshot=make({"AL":counter},items=counts);counts[sig]=99
                assert view(snapshot)==(checked,(count,last))
                assert view(make({"AL":counter},items={(sig[0]+1,*sig[1:]):count}))==(checked,None)
                assert view(make({"AL":counter},items={(*sig,0):count}))==(checked,None)
    report={"任務範圍":1258,"已有勾選分支":5449,"新增勾選分支":len(missing),"完整勾選分支":len(all_arms),
            "道具數量顯示分支":len(inventory),"兩集合交集":0,"已重播分支":len(audit),"原生分支":audit}
    (HERE/"evidence.json").write_text(json.dumps(report,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    print("PASS",len(missing),len(inventory),len(audit))
