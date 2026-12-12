"""Read-only 69172 scene 14 analysis. No Lua execution, builds, service or saves."""
from pathlib import Path
from collections import Counter
from itertools import product
import hashlib
import json
import sys

HERE=Path(__file__).resolve().parent
HAND=HERE.parents[1]/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b

BASE="501c7e7"
SHA="73a0326ccc84c6e3003f28e7043b50a8d9ff27a8b71e18162e7f60832cded9be"
MENUS=(451,571,710,827,969)

def model(answers):
    score=2
    history=[]
    for a in answers:
        if not 0<=a<=3:raise ValueError("menu outside tested domain")
        if not a:continue
        q=len(history)
        if q<4:
            score+=((2,1,-1),(1,-1,2),(1,3,-2),(-2,3,1))[q][a-1]
        else:
            score=(score+10,score+10 if score>=5 else 5,score-10)[a-1]
        history.append(score)
        if score>=10:return "threshold",history
        if score<=0 or len(history)==5:return "cancel",history
    return "waiting",history

def inspect_code(fn,decoded):
    # Independently read raw operands. Normalized EQ constants can look like register numbers.
    names={0:"MOVE",1:"LOADK",2:"LOADBOOL",3:"LOADNIL",6:"GETTABLE",11:"SELF",
           12:"ADD",13:"SUB",22:"JMP",23:"EQ",24:"LT",25:"LE",28:"CALL",30:"RETURN"}
    raw=[]
    assert len(decoded)==len(fn.code)==1127
    for pc,word in enumerate(fn.code):
        op=names[word&63]
        a=(word>>6)&255
        x,y=(word>>23)&511,(word>>14)&511
        if op=="LOADK":x,y=word>>14,0
        if op=="JMP":x,y=pc+1+(word>>14)-131071,0
        raw.append((op,a,x,y))
        if op in ("GETTABLE","SELF","EQ"):
            if x>=256:x=fn.consts[x-256]
            if y>=256:y=fn.consts[y-256]
        if op=="LOADK":x=fn.consts[x]
        assert decoded[pc]==(op,a,x,y),pc
        if op=="LOADBOOL":assert y==0
        if op in ("LT","LE","EQ"):assert decoded[pc+1][0]=="JMP"
        if op=="CALL":assert a>=6
        if op not in ("JMP","LT","LE","EQ","RETURN") and a<=5:
            assert a in (3,4,5) and op in ("MOVE","LOADK","ADD","SUB")
    assert [i for i,x in enumerate(decoded) if x[3]=="Menu"]==list(MENUS)
    assert [i for i,x in enumerate(decoded) if x[3]=="CancelEventScene"]==[191]
    assert decoded[192]==("CALL",7,2,1) and decoded[153]==("JMP",0,1080,0)
    assert decoded[1126]==("RETURN",0,1,0)
    for j,pc in enumerate(MENUS,1):
        assert all(decoded[pc+i+1][3].endswith(f"_A{j}_000_{i:03}") for i in range(1,4))
        assert decoded[pc+5:pc+9]==[("CALL",7,6,2),("MOVE",5,7,0),("EQ",1,5,0),("JMP",0,pc,0)]
    return raw

def trace(raw,consts,answers):
    # Static slice of score, index and answer registers. No calls to game code.
    regs={}
    consumed=0
    history=[]
    prompts=[]
    pc=0
    def rk(i):return consts[i-256] if i>=256 else regs[i]
    for _ in range(20000):
        op,a,x,y=raw[pc]
        if pc==84 and regs[4]>0:history.append(regs[3])
        if pc in (192,1080):
            return ("cancel" if pc==192 else "threshold"),history,prompts
        if pc in MENUS:
            prompts.append(pc)
            if consumed==len(answers):return "waiting",history,prompts
            regs[7]=answers[consumed]
            consumed+=1
        if op=="JMP":
            pc=x
            continue
        if op in ("EQ","LT","LE"):
            left,right=rk(x),rk(y)
            value={"EQ":left==right,"LT":left<right,"LE":left<=right}[op]
            pc+=1 if value==bool(a) else 2
            continue
        if op=="RETURN":raise AssertionError("unexpected end")
        if a in (3,4,5):
            if op=="MOVE":regs[a]=regs[x]
            elif op=="LOADK":regs[a]=consts[x]
            elif op=="ADD":regs[a]=rk(x)+rk(y)
            elif op=="SUB":regs[a]=rk(x)-rk(y)
            else:raise AssertionError(pc)
        pc+=1
    raise AssertionError("unbounded trace")

def collect():
    if not __debug__:raise RuntimeError("assertions required")
    short=b.module(HAND/"short-main")
    row,=short.sources([69172])
    n,t,k,line,ref,ops,tab,seqs,digest=row
    src=b.read(HAND/"objective-args/sources.json")[str(n)]["raw"]
    data=(short.m.ARCH/src).read_bytes()
    assert hashlib.sha256(data).hexdigest()==digest==SHA
    fn=short.m.registered(data)["OnScene00014"]
    raw=inspect_code(fn,ops["OnScene00014"])
    assert [ops["OnScene00018"][i][3] for i in (690,696)]==["QuestReward","QuestCompleted"]
    assert ops["OnScene00019"][267][3]=="Menu"
    routes={}
    prefixes=set()
    for path in product((1,2,3),repeat=5):
        result,scores,prompts=trace(raw,fn.consts,path)
        assert (result,scores)==model(path) and result!="waiting"
        end=path[:len(scores)]
        assert prompts==list(MENUS[:len(end)])
        routes["".join(map(str,end))]=dict(result=result,scores=scores)
        for i in range(len(end)):prefixes.add(end[:i])
    for path in prefixes:
        outcome,history,menus=trace(raw,fn.consts,path+(0,0))
        assert (outcome,history)==model(path) and outcome=="waiting"
        assert menus==list(MENUS[:len(path)])+[MENUS[len(path)]]*3
    counts=Counter((v["result"],len(key)) for key,v in routes.items())
    assert counts=={("threshold",4):6,("threshold",5):91,("cancel",2):1,
                    ("cancel",3):2,("cancel",4):3,("cancel",5):80}
    assert len(prefixes)==91 and not any(key[:i] in routes for key in routes for i in range(1,len(key)))
    return dict(base=BASE,quest=n,scene=14,source=src,sha256=SHA,live=False,registered=False,
                completed=False,threshold=97,cancel=86,firstEndpoints=len(routes),zeroReasks=len(prefixes),
                open=["host-cancel","dispatch","scene-19","quest-advance","reward"],routes=routes)

if __name__=="__main__":
    result=collect()
    (HERE/"verified.json").write_text(json.dumps(result,indent=1)+"\n",encoding="utf8",newline="\n")
    print({k:v for k,v in result.items() if k!="routes"})
