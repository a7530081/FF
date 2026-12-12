"""Prove the full control-flow shapes; never invoke a game script or R10 executable."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
FIVE=HERE.parent/"optional-objective-args"
sys.path.insert(0,str(FIVE))
from five import indexed,ROOT,rows,hw,groups,parse,decode_ins,prefix,number,VERSIONS


def decoded(f,ops):
    out=[]
    for op,a,b,c in ops:
        if op=="LOADK":b=("K",f.consts[b])
        elif op in {"SELF","GETTABLE","LT","LE","EQ"}:
            if b>=256:b=("K",f.consts[b-256])
            if c>=256:c=("K",f.consts[c-256])
        out.append((op,a,b,c))
    return out


def K(v):return ("K",v)


def get(reg,name):
    return [("SELF",reg,1,K(name)),("MOVE",reg+2,3,0),("CALL",reg,3,2)]


def classify(q,b):
    ret=("RETURN",5,3,0)
    if q in (66771,66784,66799):
        t=4 if q==66784 else 3
        expected=get(5,"GetQuestUI8AH")+[("LT",0,5,K(t)),("JMP",0,6,0)]+get(5,"GetQuestUI8AH")
        expected+=[("LOADK",6,K(t+1),0),ret,("JMP",0,13,0)]+get(5,"GetQuestUI8AH")+[("LOADK",6,K(0),0),ret]
        rule=dict(kind="threshold",threshold=t,below=t+1)
    elif q in (67042,67102):
        field="CH" if q==67042 else "BL"
        expected=get(5,"GetQuestUI8AL")+[("LT",0,5,K(1)),("JMP",0,9,0)]+get(5,"GetQuestUI8"+field)
        expected+=[("LE",0,K(1),5),("JMP",0,4,0),("LOADK",5,K(0),0),("LOADK",6,K(1),0),ret,("JMP",0,24,0)]
        expected+=get(5,"GetQuestUI8"+field)+[("LOADK",6,K(1),0),ret]
        rule=dict(kind="counter-gate",field=field)
    elif q==67105:
        expected=get(5,"GetQuestUI16A")+[("SELF",6,1,K("GetNeedDailySupplyPoint")),("CALL",6,2,0),("RETURN",5,0,0)]
        rule=dict(kind="daily-supply")
    elif q==70917:
        expected=[("SELF",5,0,K("GetCompletedCustomTodoCount")),("MOVE",7,1,0),("CALL",5,3,3),
                  ("EQ",0,5,6),("JMP",0,1,0),("LOADK",6,K(0),0),("MOVE",7,5,0),("MOVE",8,6,0),("RETURN",7,3,0)]
        rule=dict(kind="custom-count")
    else:
        raise ValueError(q)
    assert b==expected,(q,b)
    return rule


def collect():
    lead={}
    for tag,_ in VERSIONS.values():
        for k,e in hw.read(FIVE/(tag+"-sources.json")).items():
            arms=[int(i) for i,a in e.get("arms",{}).items() if "open" in a and a["reads"] not in (["GetCustomTodoWork"],["GetNumOfItems"])]
            if e["status"]=="sequence-prefix-open" or arms:
                assert len(arms)<=1 and (not arms or arms==[0])
                lead[int(k)]=(e,arms)
    assert len(lead)==19
    refs=indexed("quest_callback_contracts.jsonl.gz",{e["callbackLine"] for e,_ in lead.values()})
    bindings=indexed("quest_script_bindings.jsonl.gz",{e["bindingLine"] for e,_ in lead.values()})
    todo=[tuple(f"TodoParams[{i}]."+n for n in ("ToDoCompleteSeq","ToDoQty","CountableNum",*(f"ToDoLocation[{j}]" for j in range(8)))) for i in range(24)]
    native=rows("Quest",["Name","Id","Expansion"]+[v for g in todo for v in g],set(lead))
    catalog={};evidence={}
    for q,(e,keys) in sorted(lead.items()):
        ref=refs[e["callbackLine"]];bound=bindings[e["bindingLine"]];scene=hw.read(ROOT/f"data/story/scenes/{q}.json")
        assert native[q]["Id"]==scene["nativeId"]==e["nativeId"] and native[q]["Name"]==scene["name"] and native[q]["Expansion"]==e["version"]
        assert bound["quest_id"]==scene["questId"]==q and bound["kind"]=="quest" and bound["logical_path"].lower() in scene["source"]["gamePath"].lower().split("|")
        rawroot=(ROOT.parent/"nj4h96/raw/luac").resolve()
        rawpath=(ROOT.parent/"nj4h96"/scene["source"]["raw"]).resolve()
        assert rawroot in rawpath.parents
        raw=rawpath.read_bytes()
        assert ref["raw_sha256"]==bound["raw_sha256"]==sha256(raw).hexdigest() and ref["member"]=="GetTodoArgs"
        funcs={f.path:f for f in hw.iter_protos(parse(raw))}
        f,=hw.registered(funcs,"GetTodoArgs")
        ops=list(map(decode_ins,f.code));sha=sha256(struct.pack("<"+"I"*len(ops),*f.code)).hexdigest()
        assert (sha,len(ops),f.nparams,f.path.replace(".","/"))==tuple(ref[k] for k in ("instruction_bytes_sha256","instruction_count","parameter_count","function_prototype_path"))
        assert f.nparams==3
        if not keys:
            b=decoded(f,ops)
            assert b==[("LOADK",3,K(0),0),("LOADK",4,K(0),0),("RETURN",3,3,0),("RETURN",0,1,0)]
            valid=[i for i,g in enumerate(todo) if native[q][g[0]] or any(native[q][v] for v in g[3:])]
            assert valid==[0,1]
            cat={i:dict(kind="always-zero-pair") for i in valid}
            pc=0
        else:
            assert prefix(f,ops) and ops[7]==("JMP",0,3,0) and number(f,ops[8],5)==number(f,ops[9],6)==0 and ops[10]==("RETURN",5,3,0)
            pc,body=next((p,b) for i,p,b in groups(f,11) if i==0)
            assert pc==e["arms"]["0"]["comparePC"] and (native[q][todo[0][0]] or any(native[q][v] for v in todo[0][3:]))
            b=decoded(f,body)
            cat={0:classify(q,b)}
        catalog[q]=cat
        evidence[q]=dict(bindingLine=e["bindingLine"],callbackLine=e["callbackLine"],nativeId=scene["nativeId"],proto=f.path,
                         rawSHA=bound["raw_sha256"],instructionSHA=sha,comparePC=pc,bodyPC=pc+2 if keys else 0,ops=b,indices=list(cat))
    return catalog,evidence


if __name__=="__main__":
    c,e=collect();print(len(c),sum(map(len,c.values())))

