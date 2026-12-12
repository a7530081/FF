"""Check only the previously unresolved item-query arms against local Lua, EXD and R10 indices."""
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import struct
import sys

HERE=Path(__file__).resolve().parent
PREV=HERE.parent/"optional-objective-args"
sys.dont_write_bytecode=True
sys.path.insert(0,str(PREV))
import five as old

def shape(f,body,params,scene):
    # Track all argument registers. Reject unknown control flow and implicit/multiple Lua call returns.
    if len(body) not in (10,19):return None
    symbol=lambda n:f.consts[n-256] if n>=256 else None
    if body[0][:3]!=("SELF",5,1) or symbol(body[0][3])!="GetNumOfItems":return None
    if body[1][:3]!=("GETTABLE",7,0) or body[2][:3]!=("GETTABLE",8,0):return None
    item_symbol=symbol(body[1][3]);mode=symbol(body[2][3])
    if mode not in ("NUM_OF_ITEMS_FILTER_NQ_AND_HQ","NUM_OF_ITEMS_FILTER_NQ_OR_HQ","NUM_OF_ITEMS_FILTER_HQ"):return None
    values=params.get(item_symbol,set())
    if len(values)!=1:return None
    item=next(iter(values))
    if type(item) is not int or item<=0 or scene["defines"].get(item_symbol,{}).get("value")!=item:return None
    if body[3:5]!=[("LOADBOOL",9,0,0),("LOADBOOL",10,1,0)]:return None
    cursor=5;extra=[]
    if len(body)==19:
        for n,op in enumerate(body[5:16]):
            value=old.number(f,op,11+n)
            if type(value) is not int:return None
            extra.append(value)
        cursor=16
    if body[cursor]!=("CALL",5,6+len(extra),2):return None
    value=old.number(f,body[cursor+1],6)
    if type(value) is not int:return None
    tail=[value]
    if len(body)==10:
        if body[7][:3]!=("GETTABLE",7,0) or body[7][3]!=body[1][3]:return None
        if body[8] not in (("LOADBOOL",8,0,0),("LOADBOOL",8,1,0)):return None
        tail.extend([item,bool(body[8][2])])
    if body[-1]!=("RETURN",5,len(tail)+2,0):return None
    return dict(signature=[item,mode,False,True,*extra],tail=tail,symbol=item_symbol)

def audit():
    read=old.hw.read
    selected={}
    for version,(tag,folder) in old.VERSIONS.items():
        eligible=set(map(int,read(old.WORK/folder/"optional-quests/inventory.json")["new"]))
        for key,row in read(PREV/f"{tag}-sources.json").items():
            wanted={int(i):a for i,a in row.get("arms",{}).items() if a.get("open") and "GetNumOfItems" in a.get("reads",[])}
            if not wanted:continue
            q=int(key)
            assert q in eligible and row["version"]==version and q not in selected
            selected[q]=(tag,version,row,wanted)
    assert sum(len(x[3]) for x in selected.values())==213
    bs=old.indexed("quest_script_bindings.jsonl.gz",{e["bindingLine"] for _,_,e,_ in selected.values()})
    rs=old.indexed("quest_callback_contracts.jsonl.gz",{e["callbackLine"] for _,_,e,_ in selected.values()})
    pairs=[(f"QuestParams[{i}].ScriptInstruction",f"QuestParams[{i}].ScriptArg") for i in range(50)]
    cols=[f"TodoParams[{i}].{k}" for i in range(24) for k in ("ToDoCompleteSeq","ToDoQty")]
    local=old.rows("Quest",["Id","Name","Expansion"]+[k for p in pairs for k in p]+cols,set(selected))
    evidence={};bindings={}
    for q,(tag,version,e,wanted) in sorted(selected.items()):
        row=local[q];scene=read(old.ROOT/f"data/story/scenes/{q}.json");src=scene["source"]
        b=bs[e["bindingLine"]];r=rs[e["callbackLine"]]
        assert (q,row["Name"],row["Id"],version)==(scene["questId"],scene["name"],scene["nativeId"],row["Expansion"])
        assert (b["kind"],b["quest_id"],Path(b["logical_path"]).stem.lower())==("quest",q,row["Id"].lower())
        assert b["logical_path"].lower() in src["gamePath"].lower().split("|")
        p=(old.ROOT.parent/"nj4h96"/src["raw"]).resolve()
        assert (old.ROOT.parent/"nj4h96/raw/luac").resolve() in p.parents
        raw=p.read_bytes();digest=sha256(raw).hexdigest()
        assert digest==r["raw_sha256"]==b["raw_sha256"] and r["member"]=="GetTodoArgs"
        f,=old.hw.registered({fn.path:fn for fn in old.hw.iter_protos(old.parse(raw))},"GetTodoArgs")
        wordsha=sha256(struct.pack("<"+"I"*len(f.code),*f.code)).hexdigest()
        assert (f.path.replace(".","/"),f.nparams,len(f.code),wordsha)==(r["function_prototype_path"],r["parameter_count"],r["instruction_count"],r["instruction_bytes_sha256"])
        ops=list(map(old.decode_ins,f.code))
        assert old.prefix(f,ops) and ops[7]==("JMP",0,3,0) and old.number(f,ops[8],5)==old.number(f,ops[9],6)==0 and ops[10]==("RETURN",5,3,0)
        params=defaultdict(set)
        for k,v in pairs:
            if row[k]:params[row[k]].add(row[v])
        arms={};checked={}
        for i,pc,body in old.groups(f,11):
            if i not in wanted:continue
            arm=wanted[i];end=pc+2+ops[pc+1][2];sq=row[f"TodoParams[{i}].ToDoCompleteSeq"]
            assert (arm["comparePC"],arm["missPC"],arm["nativeCompleteSeq"])==(pc,end,sq)
            a=shape(f,body,params,scene)
            proof=dict(comparePC=pc,missPC=end,returnPC=pc+len(body)+1,todoCompleteSeq=sq,todoQty=row[f"TodoParams[{i}].ToDoQty"])
            if a is None:proof["open"]="unrecognized operands"
            else:
                proof.update(querySymbol=a.pop("symbol"),**a)
                arms[i]=a
            checked[i]=proof
        assert checked.keys()==wanted.keys()
        if arms:bindings[q]=arms
        evidence[q]=dict(version=tag,script=b["logical_path"],rawSHA=digest,bodySHA=wordsha,proto=f.path,bindingLine=e["bindingLine"],
                         callbackLine=e["callbackLine"],arms=checked)
    items=old.rows("Item",["Name"],{a["signature"][0] for arms in bindings.values() for a in arms.values()})
    for q,entry in evidence.items():
        for i,proof in entry["arms"].items():
            if "signature" in proof:
                name=items.get(proof["signature"][0],{}).get("Name")
                if not name:
                    proof["open"]="missing named Item row";del bindings[q][i]
                else:proof["itemName"]=name
    return bindings,evidence
