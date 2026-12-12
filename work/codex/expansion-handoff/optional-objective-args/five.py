"""Follow only the indexed GetTodoArgs records and their original scripts; never execute a callback."""
from collections import Counter,defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
ROOT=WORK.parents[1]
HW=WORK/"hw-base/optional-objectives"
sys.path.insert(0,str(HW))
import audit as hw
from patterns import prefix,number,groups,pair,complex_pair,getter_names
from luab_decode import parse,decode_ins
from native import rows,SCHEMA

VERSIONS={0:("arr","arr-post"),2:("sb","sb-base"),3:("shb","shb-base"),4:("ew","ew-base"),5:("dt","dt-base")}


def indexed(filename, lines):
    out={}
    path=SCHEMA.parents[3]/"modules/quests/data"/filename
    with gzip.open(path,"rt",encoding="utf8") as stream:
        for line,text in enumerate(stream,1):
            if line in lines:out[line]=json.loads(text)
    assert out.keys()==lines
    return out


def collect():
    lookup={int(q):v for q,v in hw.read(HERE.parent/"optional-callback-index/verified.json")["lookup"].items()}
    scope={int(q):v for v,(_,folder) in VERSIONS.items() for q in hw.read(WORK/folder/"optional-quests/inventory.json")["new"]}
    assert lookup.keys()==scope.keys() and len(scope)==3207
    registered={q:v for q,v in lookup.items() if type(v) is list}
    assert len(registered)==3150
    bindings=indexed("quest_script_bindings.jsonl.gz",{v[0] for v in registered.values()})
    refs=indexed("quest_callback_contracts.jsonl.gz",{v[1] for v in registered.values()})
    names=[(f"QuestParams[{i}].ScriptInstruction",f"QuestParams[{i}].ScriptArg") for i in range(50)]
    todo=[tuple(f"TodoParams[{i}]."+n for n in ("ToDoCompleteSeq","ToDoQty","CountableNum",*(f"ToDoLocation[{j}]" for j in range(8)))) for i in range(24)]
    native=rows("Quest",["Name","Expansion","Id"]+[f for cols in names+todo for f in cols],set(registered))
    rawroot=(ROOT.parent/"nj4h96/raw/luac").resolve()
    slots={};sources={}
    for q,version in sorted(scope.items()):
        info=sources[q]=dict(version=version)
        if q not in registered:
            proof=lookup[q]
            assert proof["noRegistration"]==["GetTodoArgs","IsTodoChecked"] and proof["version"]==version
            info.update(status="no-direct-registration",bindingLine=proof["bindingLine"])
            continue
        n=native[q];lines=registered[q];binding=bindings[lines[0]];ref=refs[lines[1]]
        scene=hw.read(ROOT/f"data/story/scenes/{q}.json");rawpath=scene["source"]["raw"]
        assert n["Expansion"]==version and (scene["questId"],scene["nativeId"],scene["name"])==(q,n["Id"],n["Name"])
        assert binding["quest_id"]==q and binding["kind"]=="quest" and Path(binding["logical_path"]).stem.lower()==n["Id"].lower()
        assert binding["logical_path"].lower() in scene["source"]["gamePath"].lower().split("|")
        rawfile=(ROOT.parent/"nj4h96"/rawpath).resolve()
        assert rawroot in rawfile.parents
        raw=rawfile.read_bytes()
        assert hashlib.sha256(raw).hexdigest()==binding["raw_sha256"]==ref["raw_sha256"] and ref["member"]=="GetTodoArgs"
        indices=list(map(int,ref["function_prototype_path"].split("/")))
        assert indices[0]==0
        f=parse(raw)
        for i in indices[1:]:f=f.protos[i]
        expected=(f.path.replace(".","/"),len(f.code),f.nparams,hashlib.sha256(struct.pack("<"+"I"*len(f.code),*f.code)).hexdigest())
        assert expected==tuple(ref[k] for k in ("function_prototype_path","instruction_count","parameter_count","instruction_bytes_sha256"))
        info.update(bindingLine=lines[0],callbackLine=lines[1],proto=f.path,nativeId=n["Id"])
        ops=list(map(decode_ins,f.code))
        if not (prefix(f,ops) and ops[7]==("JMP",0,3,0) and number(f,ops[8],5)==number(f,ops[9],6)==0 and ops[10]==("RETURN",5,3,0)):
            info["status"]="sequence-prefix-open";continue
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
            expr=pair(f,body) or complex_pair(f,body,scene,params) or hw.filtered_pair(f,body,scene,params)
            if expr is None:
                arm.update(open="unmatched-return",reads=getter_names(f,body));continue
            active[index]=expr;arm["returns"]=expr
        if ops[end:]!=[("RETURN",0,1,0)]:info["unmatchedTailPC"]=end
        if active:slots[q]=active
        info["status"]="supported-index" if active else "no-supported-index"
    return slots,sources


if __name__=="__main__":
    s,e=collect()
    print(Counter(v["status"] for v in e.values()),sum(map(len,s.values())))

