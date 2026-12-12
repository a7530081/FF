"""Locate source-matched objective callbacks for the five supplements outside the HW audit."""
import gzip
import hashlib
import json
import struct
import sys
from collections import Counter,defaultdict
from pathlib import Path

HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
ROOT=WORK.parents[1]
RAW=(ROOT.parent/"nj4h96"/"raw/luac").resolve()
R10=ROOT.parent/"FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/modules/quests/data"
sys.path[:0]=[str(ROOT/"tools/story"),str(WORK/"sb-base/tools")]
from luab_decode import parse,iter_protos,decode_ins
from routes import scan

VERSIONS={"arr-post":0,"sb-base":2,"shb-base":3,"ew-base":4,"dt-base":5}
MEMBERS=("GetTodoArgs","IsTodoChecked")


def read(path):
    return json.loads(path.read_bytes())


def records(name):
    with gzip.open(R10/(name+".jsonl.gz"),"rt",encoding="utf8") as stream:
        for line,text in enumerate(stream,1):
            yield line,json.loads(text)


def hooks(raw):
    funcs={f.path:f for f in iter_protos(parse(raw))}
    found=defaultdict(list)
    for parent in funcs.values():
        ops=list(map(decode_ins,parent.code))
        for closure,store in zip(ops,ops[1:]):
            if closure[0]!="CLOSURE" or store[0]!="SETTABLE" or closure[1]!=store[3] or store[2]<256:
                continue
            member=parent.consts[store[2]-256]
            if member in MEMBERS:
                f=funcs[f"{parent.path}.{closure[2]}"]
                digest=hashlib.sha256(struct.pack(f"<{len(f.code)}I",*f.code)).hexdigest()
                found[member].append((f.path,len(f.code),f.nparams,digest))
    return found


def build(quest=None):
    scope={}
    for folder,version in VERSIONS.items():
        for q in read(WORK/folder/"optional-quests/inventory.json")["new"]:
            if quest is not None and int(q)!=quest:
                continue
            assert int(q) not in scope
            scope[int(q)]=version
    native={q:v for q,v in scan("Quest",[0,1,2]) if q in scope}
    assert len(native)==len(scope) and all(r[0] and r[2]==scope[q] for q,r in native.items())
    bindings=defaultdict(list)
    for line,r in records("quest_script_bindings"):
        if r["kind"]=="quest" and r["quest_id"] in scope:
            bindings[r["quest_id"]].append((line,r["logical_path"].lower(),r["raw_sha256"]))
    hashes={r[2] for candidates in bindings.values() for r in candidates}
    expected=defaultdict(list)
    for line,r in records("quest_callback_contracts"):
        if r["raw_sha256"] not in hashes or r["member"] not in MEMBERS:
            continue
        expected[r["raw_sha256"],r["member"]].append((line,r["function_prototype_path"].replace("/","."),r["instruction_count"],
                                                     r["parameter_count"],r["instruction_bytes_sha256"]))
    by_version=defaultdict(Counter)
    index={}
    for q,(name,symbol,version) in sorted(native.items()):
        stats=by_version[version]
        stats["scope"]+=1
        row={"quest":q,"version":version}
        index[q]=row
        path=ROOT/f"data/story/scenes/{q}.json"
        if not path.is_file():
            row["open"]="no scene projection"
            continue
        d=read(path)
        if (d["questId"],d["nativeId"],d["name"])!=(q,symbol,name):
            row["open"]="projection identity mismatch"
            continue
        source=d["source"]
        p=(RAW.parents[1]/source["raw"]).resolve()
        if not p.is_relative_to(RAW) or not p.is_file():
            row["open"]="raw script unavailable"
            continue
        raw=p.read_bytes()
        digest=hashlib.sha256(raw).hexdigest()
        paths=source["gamePath"].lower().split("|")
        matches=[line for line,game,sha in bindings[q] if game in paths and sha==digest
                 and Path(game).name==symbol.lower()+".luab"]
        if len(paths)>1:
            row["projectionPaths"]=paths
        if len(matches)!=1:
            row["open"]="no unique matching R10 binding"
            continue
        row.update(raw=source["raw"],bindingLine=matches[0],sha256=digest)
        stats["sourceMatched"]+=1
        got=hooks(raw)
        for member in MEMBERS:
            actual=got.get(member,[])
            lead=expected.get((digest,member),[])
            if len(actual)==len(lead)==1 and tuple(lead[0][1:])==actual[0]:
                row[member]=lead[0]
                stats[member]+=1
            elif actual or lead:
                row.setdefault("openMembers",[]).append(member)
            else:
                row.setdefault("noRegistration",[]).append(member)
        if all(m in row for m in MEMBERS):
            stats["both"]+=1
    return by_version,index


def main():

    if len(sys.argv)==3 and sys.argv[1]=="--quest":
        q=int(sys.argv[2])
        _,index=build(q)
        print(json.dumps(index.get(q),ensure_ascii=False,indent=1))
        return
    if len(sys.argv)!=1:
        raise ValueError("expected no options or --quest ID")
    counts,index=build()
    # Complete function digests and prototype paths can be regenerated for individual quests.
    lookup={}
    for q,row in index.items():
        if all(m in row for m in MEMBERS):
            lookup[q]=[row["bindingLine"],*(row[m][0] for m in MEMBERS)]
        else:
            lookup[q]=row
    result=dict(scope=len(index),byExpansion=counts,lookup=lookup)
    (HERE/"verified.json").write_text(json.dumps(result,ensure_ascii=False,separators=(",",":")).replace('],"','],\n"')+"\n",encoding="utf8",newline="\n")
    print(json.dumps(counts,sort_keys=True))


if __name__=="__main__":
    main()

