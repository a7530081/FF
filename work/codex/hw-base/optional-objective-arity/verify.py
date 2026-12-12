"""Read a single local script, cross-check its R10 digest and replay the separate opt-in rule."""
from dataclasses import replace
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE.parent/"optional-objectives"))
import audit as native

def main():
    q=69264
    colpairs=[(f"QuestParams[{i}].ScriptInstruction",f"QuestParams[{i}].ScriptArg") for i in range(50)]
    row=native.rows("Quest",["Name","Id","Expansion","TodoParams[1].ToDoQty","TodoParams[1].ToDoCompleteSeq"]+
                    [c for p in colpairs for c in p],{q})[q]
    assert (row["Name"],row["Expansion"],row["TodoParams[1].ToDoQty"],row["TodoParams[1].ToDoCompleteSeq"])==("依然砥礪前行",1,1,2)
    match=[i for i,(k,v) in enumerate(colpairs) if row[k]=="RITEM0"]
    assert len(match)==1 and row[colpairs[match[0]][1]]==5768
    item=native.rows("Item",["Name"],{5768})[5768]["Name"]
    scene=native.read(native.ROOT/f"data/story/scenes/{q}.json")
    assert scene["nativeId"]==row["Id"] and scene["defines"]["RITEM0"]["value"]==5768 and item
    src=scene["source"];file=(native.ROOT.parent/"nj4h96"/src["raw"]).resolve()
    assert (native.ROOT.parent/"nj4h96/raw").resolve() in file.parents
    raw=file.read_bytes();digest=sha256(raw).hexdigest()
    r10=native.SCHEMA.parents[3]/"modules/quests/data"
    eligible=[b for b in native.records(r10/"quest_script_bindings.jsonl.gz") if b["kind"]=="quest" and b["quest_id"]==q]
    binding,=[b for b in eligible if b["raw_sha256"]==digest and b["logical_path"].lower() in src["gamePath"].lower().split("|")]
    assert Path(binding["logical_path"]).stem.lower()==row["Id"].lower()
    funcs={f.path:f for f in native.iter_protos(native.parse(raw))}
    callback,=native.registered(funcs,"GetTodoArgs")
    ref,=[r for r in native.records(r10/"quest_callback_contracts.jsonl.gz") if r["member"]=="GetTodoArgs" and r["raw_sha256"]==digest]
    words=struct.pack("<"+"I"*len(callback.code),*callback.code)
    assert (callback.path,callback.nparams,len(callback.code))==("0.1.3",3,56)
    assert (ref["function_prototype_path"],ref["parameter_count"],ref["instruction_count"],ref["instruction_bytes_sha256"])==("0/1/3",3,56,sha256(words).hexdigest())
    ops=list(map(native.decode_ins,callback.code))
    assert native.prefix(callback,ops)
    assert ops[7]==("JMP",0,3,0) and native.number(callback,ops[8],5)==native.number(callback,ops[9],6)==0 and ops[10]==("RETURN",5,3,0)
    assert ops[11]==("EQ",0,2,259) and callback.consts[3]==0 and ops[12]==("JMP",0,6,0)
    assert ops[19:32]==[("EQ",0,2,261),("JMP",0,11,0),("SELF",5,1,262),("GETTABLE",7,0,263),
        ("GETTABLE",8,0,264),("LOADBOOL",9,0,0),("LOADBOOL",10,1,0),("CALL",5,6,2),
        ("LOADK",6,9,0),("GETTABLE",7,0,263),("LOADBOOL",8,0,0),("RETURN",5,5,0),("JMP",0,23,0)]
    assert callback.consts[5:10]==[1,"GetNumOfItems","RITEM0","NUM_OF_ITEMS_FILTER_NQ_OR_HQ",2]
    arm,=[s for s in scene["hooks"]["GetTodoArgs"]["steps"] if len(s["args"])==4]
    assert arm["args"]==[{"expr":"p1:GetNumOfItems(RITEM0, NUM_OF_ITEMS_FILTER_NQ_OR_HQ, false, true)"},2,{"define":"RITEM0"},False]
    source=(HERE/"display.py").read_text("utf-8-sig").splitlines()
    dest="tools/hw_optional_objective_arity/display.py"
    patch=HERE/"display.patch"
    patch.write_text(f"diff --git a/{dest} b/{dest}\nnew file mode 100644\n--- /dev/null\n+++ b/{dest}\n@@ -0,0 +1,{len(source)} @@\n"+"".join("+"+line+"\n" for line in source),encoding="utf8",newline="\n")
    with TemporaryDirectory(dir=HERE) as temp:
        tree=Path(temp)
        subprocess.run(["git","init","--quiet"],cwd=tree,check=True)
        for flags in (["--check"],[]):subprocess.run(["git","apply",*flags,patch],cwd=tree,check=True)
        spec=importlib.util.spec_from_file_location("arity_preview",tree/dest)
        pkg=importlib.util.module_from_spec(spec);spec.loader.exec_module(pkg)
        count=pkg.CountResult("a",5768,"NUM_OF_ITEMS_FILTER_NQ_OR_HQ",False,True,11)
        snap=pkg.Snapshot("a",q,2,23,count)
        def preview(s=snap,owner="a",id_=q,stage=2,index=1,enabled=True):
            return pkg.display(owner,id_,stage,index,s,enabled=enabled)
        for amount in (0,1,2,11,500):
            expected=(amount,2,5768,False)
            actual=preview(replace(snap,quantity=replace(count,count=amount)))
            assert actual==expected and type(actual[3]) is bool
        assert preview()==preview() and preview(enabled=False) is None
        assert preview(replace(snap,sequence=23,quantity=None),stage=23)==(0,0)
        for other in (0,2,3,4,True):
            assert preview(index=other) is None
            assert preview(replace(snap,sequence=23),stage=23,index=other) is None
        for bad in (replace(count,character="b"),replace(count,item=5769),replace(count,mode="NUM_OF_ITEMS_FILTER_HQ"),
                    replace(count,first_flag=True),replace(count,second_flag=False),replace(count,first_flag=0),replace(count,second_flag=1),
                    replace(count,count=-1),replace(count,count=True),None):
            assert preview(replace(snap,quantity=bad)) is None
        assert preview(replace(snap,seq_zero=None)) is None and preview(replace(snap,seq_zero=False)) is None
        assert preview(owner="b") is None and preview(id_=q+1) is None and preview(stage=3) is None
    evidence=dict(quest=q,name=row["Name"],slot=1,script=binding["logical_path"],rawSHA256=digest,callback="GetTodoArgs",
                  proto=callback.path,bodySha256=sha256(words).hexdigest(),instructions=len(ops),slotOnePC=list(range(19,32)),
                  sequenceZeroReturnPC=10,ordinaryReturnPC=30,quantityField=1,nativeCompleteSeq=2,item=item,itemId=5768,
                  questParamIndex=match[0],sample=list((11,2,5768,False)),guardSample=[0,0],negativeCasesPassed=True)
    (HERE/"verified.json").write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(q,item,evidence["sample"],evidence["guardSample"])
if __name__=="__main__":main()
