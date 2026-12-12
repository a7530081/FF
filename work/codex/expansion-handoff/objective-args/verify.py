"""Inspect registered handlers and exact Lua instruction templates. Only the Python proposal is executed."""
from collections import Counter,defaultdict
import hashlib,json,subprocess,sys
from pathlib import Path
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
CODEX=HERE.parents[1];ROOT=CODEX.parents[1]
sys.path.insert(0,str(ROOT/"tools/story"))
from luab_decode import parse,iter_protos,decode_ins
def read(p):return json.loads(p.read_bytes())
def write(n,d): (HERE/n).write_text(json.dumps(d,indent=1,ensure_ascii=False)+"\n",encoding="utf8",newline="\n")
def sym(fn,k):
    return fn.consts[k-256] if k>=256 and k-256<len(fn.consts) else None
def registered(funcs,n):
    matches=[]
    for f in funcs.values():
        ops=list(map(decode_ins,f.code))
        for a,b in zip(ops,ops[1:]):
            if a[0]=="CLOSURE" and b[0]=="SETTABLE" and a[1]==b[3] and sym(f,b[2])==n:matches.append(funcs[f"{f.path}.{a[2]}"])
    return matches
def prefix(f,ops):
    return (f.nparams==3 and len(ops)>=11 and ops[0][:3]==("SELF",3,0) and sym(f,ops[0][3])=="GetQuestId" and ops[1]==("CALL",3,2,2)
            and ops[2][:3]==("SELF",4,1) and sym(f,ops[2][3])=="GetQuestSequence" and ops[3:5]==[("MOVE",6,3,0),("CALL",4,3,2)]
            and ops[5][:3]==("GETTABLE",5,0) and sym(f,ops[5][3])=="SEQ_0" and ops[6]==("EQ",0,4,5))
def number(f,op,reg):
    if op[0]=="LOADK" and op[1]==reg and type(f.consts[op[2]]) is int:return f.consts[op[2]]
def groups(f,start):
    ops=list(map(decode_ins,f.code));pc=start;seen=set()
    while pc+1<len(ops) and ops[pc][:3]==("EQ",0,2) and ops[pc+1][0]=="JMP":
        key=sym(f,ops[pc][3]);end=pc+2+ops[pc+1][2]
        if type(key) is not int or key in seen or not pc+2<end<=len(ops):break
        seen.add(key)
        body=ops[pc+2:end]
        if body and body[-1][0]=="JMP":body=body[:-1]
        yield key,pc,body
        pc=end
def pair(f,body):
    if len(body)==3 and body[-1]==("RETURN",5,3,0):
        a=number(f,body[0],5);b=number(f,body[1],6)
        if a is not None and b is not None:return [a,b]
    if len(body)==5 and body[0][:3]==("SELF",5,1) and body[1:3]==[("MOVE",7,3,0),("CALL",5,3,2)] and body[4]==("RETURN",5,3,0):
        getter=sym(f,body[0][3]);b=number(f,body[3],6)
        if getter in {"GetQuestUI8"+a+b for a in "ABCDEF" for b in "LH"} and b is not None:return [getter[11:],b]
def complex_pair(f, body, scene, native_params):
    def getter(block,reg,field):
        return (len(block)==3 and block[0][:3]==("SELF",reg,1) and sym(f,block[0][3])=="GetQuestUI8"+field
                and block[1:]==[("MOVE",reg+2,3,0),("CALL",reg,3,2)])
    if len(body)==10 and getter(body[:3],5,"AL") and getter(body[3:6],6,"BH"):
        if (body[6][:3]==("MUL",6,6) and sym(f,body[6][3])==16 and body[7]==("ADD",5,5,6)
            and number(f,body[8],6)==0 and body[9]==("RETURN",5,3,0)):
            return [{"packed":["AL","BH"]},0]
    if len(body)==16 and getter(body[:3],5,"AH"):
        if (body[3][:3]==("LT",0,5) and type(sym(f,body[3][3])) is int and body[4]==("JMP",0,6,0)
            and getter(body[5:8],5,"AH") and getter(body[11:14],5,"AH") and body[10][0]=="JMP"
            and number(f,body[8],6)==number(f,body[14],6)==0 and body[9]==body[15]==("RETURN",5,3,0)):
            return ["AH",0]  # Both branches return exactly the same pair.
    if len(body) in (8,19) and body[0][:3]==("SELF",5,1) and sym(f,body[0][3])=="GetNumOfItems":
        if body[1][:3]!=("GETTABLE",7,0) or body[2][:3]!=("GETTABLE",8,0):return
        symbol=sym(f,body[1][3]);filter_=sym(f,body[2][3])
        if symbol not in scene["defines"] or filter_!="NUM_OF_ITEMS_FILTER_NQ_AND_HQ":return
        item=scene["defines"][symbol]["value"]
        if type(item) is not int or item<=0 or native_params.get(symbol)!=item:return
        if body[3:5]!=[("LOADBOOL",9,0,0),("LOADBOOL",10,1,0)]:return
        extra=[number(f,op,11+i) for i,op in enumerate(body[5:-3])]
        if any(v is None for v in extra) or body[-3]!=("CALL",5,6+len(extra),2) or body[-1]!=("RETURN",5,3,0):return
        last=number(f,body[-2],6)
        if last is not None:
            return [{"itemCount":[item,filter_,False,True,*extra],"symbol":symbol},last]

def compact(rel,s):
    lines=s.splitlines()
    return f"diff --git a/{rel} b/{rel}\nnew file mode 100644\n--- /dev/null\n+++ b/{rel}\n@@ -0,0 +1,{len(lines)} @@\n"+"".join("+"+l+"\n" for l in lines)
def getter_names(f,block):
    return sorted({sym(f,c) for op,a,b,c in block if op=="SELF" and isinstance(sym(f,c),str)})
scopes={"arr":{r["id"] for r in read(CODEX/"arr-base/quest-status.json")}}
for tag in ("hw","sb","shb","ew","dt"):scopes[tag]={r["id"] for r in read(CODEX/f"{tag}-base/quest-status.json") if r["group"]=="main"}
scope_ids=set.union(*scopes.values())
assert len(scope_ids)==1258
sys.path.insert(0,str(CODEX/"sb-base/tools"))
from routes import scan
params={q:dict(zip(v[:50],v[50:])) for q,v in scan("Quest",range(50,150)) if q in scope_ids}
slots={};audit={};statuses=Counter();cross=Counter();unknown=Counter()
for version,ids in scopes.items():
    for q in sorted(ids):
        scene=read(ROOT/f"data/story/scenes/{q}.json")
        raw=(ROOT.parent/"nj4h96"/scene["source"]["raw"]).read_bytes()
        funcs={f.path:f for f in iter_protos(parse(raw))};hooks=registered(funcs,"GetTodoArgs");checks=registered(funcs,"IsTodoChecked")
        row=dict(raw=scene["source"]["raw"],sha256=hashlib.sha256(raw).hexdigest(),version=version)
        audit[q]=row
        if len(hooks)!=1:row["hookCount"]=len(hooks);row["status"]="no-unique-handler";statuses[row["status"]]+=1;continue
        f=hooks[0];ops=list(map(decode_ins,f.code));row["proto"]=f.path
        if not(prefix(f,ops) and ops[7]==("JMP",0,3,0) and number(f,ops[8],5)==number(f,ops[9],6)==0 and ops[10]==("RETURN",5,3,0)):
            row["status"]="unknown-prefix";statuses[row["status"]]+=1;continue
        checkarms={}
        if len(checks)==1:
            h=checks[0];hops=list(map(decode_ins,h.code))
            if prefix(h,hops) and hops[7:10]==[("JMP",0,2,0),("LOADBOOL",5,0,0),("RETURN",5,2,0)]:
                row["checkedProto"]=h.path
                checkarms={key:(pc,b) for key,pc,b in groups(h,10)}
        active={};row["arms"]={}
        for key,pc,body in groups(f,11):
            p=pair(f,body) or complex_pair(f,body,scene,params[q])
            info=dict(pc=pc)
            row["arms"][key]=info
            if p is None:
                info["openCalls"]=getter_names(f,body);unknown[tuple(info["openCalls"])]+=1;continue
            active[key]=p;info["pair"]=p
            if key not in checkarms:kind="checked-arm-unresolved"
            else:
                cpc,cb=checkarms[key];names=getter_names(h,cb);info.update(checkedPc=cpc,checkedReads=names)
                own={"GetQuestUI8"+x for x in p if type(x) is str}
                if type(p[0]) is dict and "itemCount" in p[0]:
                    kind="host-item-count";info["numericFilter"]="unresolved"
                elif type(p[0]) is dict and "packed" in p[0]:
                    kind="packed-counter-pair"
                elif not own:kind="literal-display"
                elif set(names)==own:kind="same-counter"
                elif not names:kind="no-checked-getter"
                else:kind="different-checked-reads"
            info["comparison"]=kind;cross[kind]+=1
        if row["arms"]:
            last=max(info["pc"] for info in row["arms"].values());end=last+2+ops[last+1][2]
            assert ops[end:]==[("RETURN",0,1,0)],(q,end,ops[end:])
        if active:slots[q]=active
        row["status"]="supported" if active else "no-simple-args";statuses[row["status"]]+=1
assert slots[70058][5]==["AH",0] and slots[70058][6]==["AL",0]
target="tools/quest-objective-args/"
patch=compact(target+"objective_args.py",(HERE/"rule.py").read_text("utf8"))+compact(target+"args.json",json.dumps(slots,separators=(",",":")))
(HERE/"args.patch").write_text(patch,encoding="utf8",newline="\n")
tests=0
with TemporaryDirectory(dir=HERE) as temp:
    subprocess.run(["git","init","-q"],cwd=temp,check=True)
    for specific in [CODEX/"expansion-handoff/objective-display/objectives.patch",HERE/"args.patch"]:subprocess.run(["git","apply",str(specific)],cwd=temp,check=True)
    sys.path[:0]=[str(Path(temp)/target),str(Path(temp)/"tools/quest-objective-display")]
    from objective_args import objective_args
    from objective_checks import checked
    used=read(Path(temp)/"tools/quest-objective-display/checks.json")
    samples=0
    for q,arms in slots.items():
        for key,p in arms.items():
            if any(type(v) is dict for v in p):
                spec,last=p
                def render(state,counts=None,seq=1):
                    return objective_args(q,seq,key,state,enabled=True,seq_zero=7,item_counts=counts)
                assert render({},seq=7)==(0,0) and render({}) is None
                if "packed" in spec:
                    for lo,hi in ((0,0),(15,1),(1,15),(15,15)):
                        assert render({"AL":lo,"BH":hi})==(lo+16*hi,last)
                    assert render({"AL":1}) is None and render({"AL":16,"BH":0}) is None
                    tests+=8
                else:
                    sig=tuple(spec["itemCount"])
                    assert render({},{sig:8})==(8,last) and render({},{sig:0})==(0,last)
                    assert render({},{sig:True}) is None and render({},{sig:-1}) is None
                    assert render({},{(sig[0]+1,*sig[1:]):8}) is None and render({},{(*sig,1):8}) is None
                    assert render({},{(sig[0],sig[1],0,1,*sig[4:]):8}) is None
                    tests+=9
                continue
            state={s:4 for s in p if type(s) is str};expected=tuple(state.get(s,s) for s in p)
            args=(q,1,key,state)
            assert objective_args(*args)==None and objective_args(*args,enabled=True)==None
            assert objective_args(*args,enabled=True,seq_zero=True)==None and objective_args(q,7,key,{},enabled=True,seq_zero=7)==(0,0)
            assert objective_args(*args,enabled=True,seq_zero=7)==expected and objective_args(q,1,9999,state,enabled=True,seq_zero=7)==None
            tests+=6
            for field in state:
                for v in (None,-1,True,16,255):
                    assert objective_args(q,1,key,{field:v},enabled=True,seq_zero=7)==None;tests+=1
                for v in (0,15):
                    assert objective_args(q,1,key,{field:v},enabled=True,seq_zero=7)==tuple(v if s==field else s for s in p);tests+=1
            old=used.get(str(q),{}).get(str(key))
            if isinstance(old,list) and old[0] in state:
                v=old[1]
                if 1<=v<=15:
                    for n in (v-1,v):
                        snapshot={old[0]:n}
                        assert checked(q,1,key,snapshot,enabled=True,seq_zero=7)==(n>=v)
                        assert objective_args(q,1,key,snapshot,enabled=True,seq_zero=7)[0]==n
                        samples+=1
summary=dict(scope=1258,quests=len(slots),supportedArms=sum(map(len,slots.values())),openArms=sum(unknown.values()),status=statuses,
             directComparison=cross,openTemplates={",".join(k):v for k,v in unknown.items()},checks=tests,pairedThresholdChecks=samples)
write("verification.json",summary);write("sources.json",audit)
print(json.dumps(summary,ensure_ascii=False))
