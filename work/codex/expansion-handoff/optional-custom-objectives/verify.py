"""Prove the tail calls and compare R10 custom table fixtures with the native TC rows."""
import gzip
import hashlib
import importlib.util
import json
import os
import struct
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
ROOT=WORK.parents[1]
R10=ROOT.parent/"FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/modules"
spec=importlib.util.spec_from_file_location("opnames",HERE.parent/"ultima-return/verify.py")
ops=importlib.util.module_from_spec(spec)
spec.loader.exec_module(ops)
sys.path.insert(0,str(WORK/"sb-base/tools"))
from routes import scan

EXPECTED=[("SELF",3,0,"GetQuestId"),("CALL",3,2,2),("SELF",4,1,"GetQuestSequence"),("MOVE",6,3,0),("CALL",4,3,2),
          ("GETTABLE",5,0,"SEQ_0"),("EQ",0,4,5),("JMP",0,11,0),("LOADK",5,0,0),("LOADK",6,0,0),("RETURN",5,3,0),
          ("EQ",0,2,0),("JMP",0,16,0),("SELF",5,0,"GetCustomTodoWork"),("TAILCALL",5,2,0),("RETURN",5,0,0),("RETURN",0,1,0)]


def data(name):
    with gzip.open(R10/name,"rt",encoding="utf8") as stream:
        for line,text in enumerate(stream,1):
            yield line,json.loads(text)


def collect():
    refs={}
    for path in (HERE.parent/"optional-objective-args").glob("*-sources.json"):
        for q,r in json.loads(path.read_bytes()).items():
            custom=[k for k,a in r.get("arms",{}).items() if a.get("reads")==["GetCustomTodoWork"]]
            if custom:
                assert custom==["0"]
                refs[int(q)]=r
    table=dict(scan("QuestCustomTodo",list(range(9))))
    leads={r["row_id"]:r["values"] for _,r in data("quest_dispatch/data/quest_custom_todo_rows.jsonl.gz")}
    assert table==leads
    locations={r["callbackLine"]:q for q,r in refs.items()}
    proven={}
    for line,r in data("quests/data/quest_callback_contracts.jsonl.gz"):
        if line not in locations:
            continue
        q=locations[line]
        scene=json.loads((ROOT/f"data/story/scenes/{q}.json").read_bytes())
        raw=(ROOT.parent/"nj4h96"/scene["source"]["raw"]).read_bytes()
        assert r["raw_sha256"]==hashlib.sha256(raw).hexdigest()
        fs={f.path:f for f in ops.iter_protos(ops.parse(raw))}
        f=fs[refs[q]["proto"]]
        assert r["member"]=="GetTodoArgs" and r["function_prototype_path"].replace("/",".")==f.path
        assert r["instruction_bytes_sha256"]==hashlib.sha256(struct.pack(f"<{len(f.code)}I",*f.code)).hexdigest()
        assert ops.instructions(f)==EXPECTED and f.nparams==3
        # For PC 11 the operand must be the literal zero, not register zero.
        raw_compare=ops.decode_ins(f.code[11])
        assert raw_compare[3]>=256 and f.consts[raw_compare[3]-256]==0
        values=table[q]
        assert values[0]==0 and 0<=values[1]<=9 and values[2:]==[6,65535,0,65535,0,65535,0]
        proven[q]=dict(name=scene["name"],version=refs[q]["version"],objective=0,required=values[2],
                       customIndex=values[1],callbackLine=line,sha256=r["raw_sha256"])
    assert set(refs)==set(proven)
    return proven


def verify():
    proven=collect()
    catalog={q:{"objective":p["objective"],"required":p["required"]} for q,p in proven.items()}
    patch=HERE/"custom-display.patch"
    parts=[]
    for name,body in (("display.py",(HERE/"display.py").read_text(encoding="utf8")),("rows.json",json.dumps(catalog))):
        path="tools/custom-todo-preview/"+name
        lines=body.rstrip().splitlines()
        parts.extend([f"diff --git a/{path} b/{path}","new file mode 100644","--- /dev/null","+++ b/"+path,
                      f"@@ -0,0 +1,{len(lines)} @@",*["+"+s for s in lines]])
    patch.write_text("\n".join(parts)+"\n",encoding="utf8",newline="\n")
    counts=Counter()
    keys=set()
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        subprocess.run(["git","apply","--no-index",str(patch)],cwd=tmp,env=dict(os.environ,GIT_CEILING_DIRECTORIES=str(HERE)),check=True)
        spec=importlib.util.spec_from_file_location("custom_replay",Path(tmp)/"tools/custom-todo-preview/display.py")
        module=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        for line,r in data("quest_dispatch/data/native_custom_todo_cases.jsonl.gz"):
            q=r["row_id"]
            if q not in proven or r["source"]!="original_table":
                continue
            v=r["row_values"]
            assert v==[0,proven[q]["customIndex"],6,65535,0,65535,0,65535,0]
            slot=r["slot"]
            pair=(None,None) if slot or r["byte_mode_invalid"] else (min(r["all_byte_work"],v[2]),v[2])
            assert list(pair)==r["native_return_values"] and r["portable_matches"] is True
            key=q,slot,r["all_byte_work"],r["all_word_work"],r["byte_mode_invalid"]
            assert key not in keys
            keys.add(key)
            snap=dict(character="A",quest=q,sequence=3,seqZero=7,selfGetCustomTodoWork=pair)
            show=module.display
            assert show("A",q,3,0,snap,enabled=True)==pair
            assert show("A",q,3,0,snap) is None
            for field,val in (("character","B"),("quest",1),("sequence",True),("seqZero",None),
                              ("selfGetCustomTodoWork",None),("selfGetCustomTodoWork",(7,6)),
                              ("selfGetCustomTodoWork",(True,6)),("selfGetCustomTodoWork",(0,5))):
                assert show("A",q,3,0,dict(snap,**{field:val}),enabled=True) is None
                counts["rejections"]+=1
            assert show("A",q,3,1,snap,enabled=True) is None
            assert show("A",q,3,0,dict(snap,seqZero=3,selfGetCustomTodoWork=None),enabled=True)==(0,0)
            counts["samples"]+=1
            counts["nilPair" if pair==(None,None) else "numberPair"]+=1
            p=proven[q]
            p.setdefault("firstFixtureLine",line)
            p["lastFixtureLine"]=line
    assert counts["samples"]==len(proven)*32
    (HERE/"verified.json").write_text(json.dumps({"counts":counts,"quests":proven},ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    print(len(proven),counts)


if __name__=="__main__":
    verify()

