"""Reconcile exact GetTodoArgs handlers against TC bytecode, Quest, scene sources, and reference hashes."""
import ast
from collections import Counter,defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
ROOT=WORK.parents[1]
OLD=WORK/"expansion-handoff/objective-args"
sys.path.insert(0,str(ROOT/"tools/story"))
from luab_decode import parse,iter_protos,decode_ins
import patterns
from patterns import registered,prefix,number,groups,pair,complex_pair,getter_names,sym
sys.path.insert(0,str(WORK/"systems/solo-round2"))
from native import rows,SCHEMA


def read(f):
    return json.loads(f.read_bytes())


def records(path):
    with gzip.open(path,"rt",encoding="utf8") as source:
        for line in source:
            yield json.loads(line)


def functions(path):
    return {f.name:ast.dump(f,include_attributes=False) for f in ast.parse(path.read_text("utf-8-sig")).body if isinstance(f,ast.FunctionDef)}


def filtered_pair(f,body,scene,params):
    # The exact filter symbol travels with the host's result. No HQ/NQ arithmetic is assumed here.
    if len(body)!=8 or body[0][:3]!=("SELF",5,1) or sym(f,body[0][3])!="GetNumOfItems":
        return None
    if body[1][:3]!=("GETTABLE",7,0) or body[2][:3]!=("GETTABLE",8,0):
        return None
    item,mode=sym(f,body[1][3]),sym(f,body[2][3])
    if mode not in ("NUM_OF_ITEMS_FILTER_HQ","NUM_OF_ITEMS_FILTER_NQ_OR_HQ"):
        return None
    value=params.get(item)
    if type(value) is not int or value<=0 or scene["defines"].get(item,{}).get("value")!=value:
        return None
    if body[3:6]!=[("LOADBOOL",9,0,0),("LOADBOOL",10,1,0),("CALL",5,6,2)] or body[7]!=("RETURN",5,3,0):
        return None
    last=number(f,body[6],6)
    if last is not None:
        return [{"itemCount":[value,mode,False,True],"symbol":item},last]


def collect():
    own=functions(HERE/"patterns.py")
    prior=functions(OLD/"verify.py")
    assert all(prior[k]==v for k,v in own.items())
    scope={int(q) for q in read(HERE.parent/"optional-quests/inventory.json")["new"]}
    assert len(scope)==621
    r10=SCHEMA.parents[3]/"modules/quests/data"
    bound=defaultdict(list)
    for row in records(r10/"quest_script_bindings.jsonl.gz"):
        if row["kind"]=="quest" and row["quest_id"] in scope:
            bound[row["quest_id"]].append(row)
    hashes={r["raw_sha256"] for rs in bound.values() for r in rs}
    reference=defaultdict(list)
    for row in records(r10/"quest_callback_contracts.jsonl.gz"):
        if row["member"]=="GetTodoArgs" and row["raw_sha256"] in hashes:
            reference[row["raw_sha256"]].append(row)
    names=[(f"QuestParams[{i}].ScriptInstruction",f"QuestParams[{i}].ScriptArg") for i in range(50)]
    todo=[tuple(f"TodoParams[{i}]."+n for n in ("ToDoCompleteSeq","ToDoQty","CountableNum",*(f"ToDoLocation[{j}]" for j in range(8)))) for i in range(24)]
    native=rows("Quest",["Name","Expansion","Id"]+[f for cols in names+todo for f in cols],scope)
    result={};slots={}
    rawroot=(ROOT.parent/"nj4h96/raw/luac").resolve()
    for q in sorted(scope):
        n=native[q]
        assert n["Expansion"]==1
        info=result[q]=dict(nativeId=n["Id"])
        source=ROOT/f"data/story/scenes/{q}.json"
        if not source.is_file():
            info["status"]="no-local-scene";continue
        scene=read(source)
        assert (scene["questId"],scene["nativeId"],scene["name"])==(q,n["Id"],n["Name"])
        path=scene["source"]["raw"]
        rawfile=(ROOT.parent/"nj4h96"/path).resolve()
        assert rawroot in rawfile.parents
        if not rawfile.is_file():
            info["status"]="no-local-script";continue
        raw=rawfile.read_bytes();digest=sha256(raw).hexdigest()
        gamepaths=scene["source"]["gamePath"].lower().split("|")
        matches=[b for b in bound[q] if b["logical_path"].lower() in gamepaths and Path(b["logical_path"]).stem.lower()==n["Id"].lower() and b["raw_sha256"]==digest]
        info.update(raw=path,rawSHA=digest)
        if len(gamepaths)>1:info["localAliases"]=gamepaths
        if len(matches)!=1:
            info["status"]="binding-open";continue
        info["binding"]=matches[0]["logical_path"]
        funcs={f.path:f for f in iter_protos(parse(raw))}
        hooks=registered(funcs,"GetTodoArgs")
        refs=reference[digest]
        if not hooks and not refs and "GetTodoArgs" not in scene["hooks"]:
            info["status"]="no-GetTodoArgs";continue
        if len(hooks)!=1 or len(refs)!=1 or scene["hooks"].get("GetTodoArgs",{}).get("params")!=3:
            info.update(status="handler-registration-open",nativeHooks=len(hooks),referenceHooks=len(refs));continue
        f=hooks[0];ref=refs[0]
        words=struct.pack("<"+"I"*len(f.code),*f.code)
        expected=(f.path.replace(".","/"),f.nparams,len(f.code),sha256(words).hexdigest())
        assert expected==tuple(ref[k] for k in ("function_prototype_path","parameter_count","instruction_count","instruction_bytes_sha256")),q
        info.update(proto=f.path,instructionCount=len(f.code),instructionSHA=expected[-1],params=f.nparams)
        ops=list(map(decode_ins,f.code))
        if not (prefix(f,ops) and ops[7]==("JMP",0,3,0) and number(f,ops[8],5)==number(f,ops[9],6)==0 and ops[10]==("RETURN",5,3,0)):
            info["status"]="sequence-prefix-open";continue
        # An item symbol used in a display branch must have one uncontested value in the native Quest row.
        values=defaultdict(set)
        for symbol,value in names:
            if n[symbol]:values[n[symbol]].add(n[value])
        params={k:next(iter(v)) for k,v in values.items() if len(v)==1}
        active={};arms=info["arms"]={};end=11
        for index,pc,body in groups(f,11):
            end=pc+2+ops[pc+1][2]
            arm=arms[index]=dict(comparePC=pc,missPC=end)
            if not 0<=index<len(todo) or not any(n[k] for k in todo[index]):
                arm["open"]="no-native-todo-slot";continue
            arm["nativeCompleteSeq"]=n[todo[index][0]]
            expr=pair(f,body) or complex_pair(f,body,scene,params) or filtered_pair(f,body,scene,params)
            if expr is None:
                arm.update(open="unmatched-return",reads=getter_names(f,body));continue
            active[index]=expr;arm["returns"]=expr
        if ops[end:]!=[("RETURN",0,1,0)]:
            info["unmatchedTailPC"]=end
        if active:slots[q]=active
        info["status"]="supported-index" if active else "no-supported-index"
    return slots,result


if __name__=="__main__":
    slots,evidence=collect()
    print(sum(map(len,slots.values())),Counter(r["status"] for r in evidence.values()))

