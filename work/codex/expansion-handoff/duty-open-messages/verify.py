"""Audit static display calls in all raw quest prototypes. Do not execute Lua or infer dispatch."""
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

HERE=Path(__file__).resolve().parent
H=HERE.parent
sys.path.insert(0,str(H/"duty-return"))
import collect_pairs as previous
from native import SCHEMA,Exh,load_page
src=previous.src
read=src.read
DATA=SCHEMA.parent/"data/rows"
LOG="LogMessageContentOpen"
DISPLAY="InstanceDungeonOpenDisplay"
IMAGE="ScreenImage"
DAWN="OpenDawnUI"
METHODS={LOG,DISPLAY,IMAGE,DAWN}
REGISTER={(69913,6,2039),(69931,24,1918),(69973,4,1189),(69985,10,1584),(70907,8,1373)}


def parameters(quests):
    fields={f"QuestParams[{j}].{key}" for j in range(50) for key in ("ScriptInstruction","ScriptArg")}
    native=src.native("Quest",quests,fields)
    tables={}
    for sheet in ("Quest","QuestDefineClient"):
        assert sha256(Exh(sheet).raw).hexdigest()==read(SCHEMA/(sheet+".json"))["header_sha256"]
    with gzip.open(DATA/"quest_tc.jsonl.gz","rt",encoding="utf8") as f:
        for line,text in enumerate(f,1):
            r=json.loads(text)
            q=r["row_id"]
            if q not in quests:continue
            table={}
            assert q not in tables
            for j in range(50):
                name=native[q][f"QuestParams[{j}].ScriptInstruction"]
                value=native[q][f"QuestParams[{j}].ScriptArg"]
                if not name:continue
                assert (name,value)==(r["values"][50+j],r["values"][100+j])
                assert name not in table
                table[name]=dict(source="Quest",slot=j,value=value,r10Line=line)
            assert {k:v["value"] for k,v in table.items()}==src.params(native[q],"QuestParams",50,"ScriptArg")
            tables[q]=table
    assert set(tables)==quests

    # Variant 2 stores all variable strings after the fixed subrow array.
    h=Exh("QuestDefineClient")
    assert h.variant==2 and h.dsz==8 and list(h.cols)==[(0,0),(7,4)]
    extra={}
    for page,_ in h.pages:
        for q,offset,_,count,body in load_page("QuestDefineClient",page)[3]:
            if q not in quests:continue
            for j in range(count):
                sub,delta,value=struct.unpack_from(">HII",body,j*10)
                pos=count*10+delta
                label=body[pos:body.index(0,pos)].decode("utf8")
                assert (q,sub) not in extra
                extra[q,sub]=(offset,label,value)
    compared=set()
    with gzip.open(DATA/"questdefineclient.jsonl.gz","rt",encoding="utf8") as f:
        for line,text in enumerate(f,1):
            r=json.loads(text)
            q,sub=r["row_id"],r["subrow_id"]
            if q not in quests:continue
            offset,key,value=extra[q,sub]
            assert offset==r["page_row_offset"] and [key,value]==r["values"]
            assert key and key not in tables[q] and (q,sub) not in compared
            compared.add((q,sub))
            tables[q][key]=dict(source="QuestDefineClient",slot=sub,value=value,r10Line=line)
    assert compared==set(extra) and len(extra)==107
    return tables


def read_calls(raw,table,ref):
    fs={f.path:f for f in src.iter_protos(src.parse(raw))}
    registered={}
    for f in fs.values():
        ops=src.instructions(f)
        for a,b in zip(ops,ops[1:]):
            if a[0]=="CLOSURE" and b[0]=="SETTABLE" and b[3]==a[1]:
                assert b[2] not in registered
                registered[b[2]]=f"{f.path}.{a[2]}"
    assert set(registered)==set(ref["callback_members"])
    names={path:name for name,path in registered.items()}
    assert len(names)==len(registered)
    nscenes=sum(name.startswith("OnScene") for name in registered)
    assert nscenes==ref["scene_callback_count"]
    counts=Counter()
    hints=[]
    singles=[]
    for path,fn in fs.items():
        # Independently cover method constants in all prototypes, including any outside registrations.
        constants=Counter(k for k in fn.consts if k in METHODS)
        ops=src.instructions(fn)
        found=Counter()
        images=[]
        calls=[]
        used=set()
        for pc,op in enumerate(ops):
            if op[0]!="SELF":continue
            _,reg,owner,method=op
            indirect=type(method) is int
            if indirect:
                assert pc>0 and ops[pc-1][:2]==("LOADK",method)
                method=ops[pc-1][2]
            if method not in METHODS:continue
            name=names[path]
            assert name.startswith("OnScene") and owner==0
            scene=int(name[7:])
            start=pc-int(indirect)
            if indirect:assert ops[start]==("LOADK",reg+2,method,0)
            n={LOG:1,DISPLAY:2,IMAGE:1,DAWN:0}[method]
            args=[]
            p=pc+1
            for j in range(n):
                target=reg+2+j
                if indirect:
                    assert ops[p][:2]==("LOADK",target) and ops[p+1]==("GETTABLE",target,0,target)
                    key=ops[p][2]
                    p+=2
                else:
                    assert ops[p][:3]==("GETTABLE",target,0)
                    key=ops[p][3]
                    p+=1
                assert type(key) is str and key in table
                args.append(dict(key=key,**table[key]))
            assert ops[p]==("CALL",reg,2+n,1)
            assert not any(o[0]=="JMP" and start<o[2]<=p for o in ops)
            found[method]+=1
            counts[method]+=1
            used.update(range(start,p+1))
            if method==DAWN:continue
            call=dict(method=method,scene=scene,proto=path,pc=start,selfPC=pc,callPC=p,
                      viaRegister=indirect,args=args)
            if method==IMAGE:images.append(call)
            else:
                assert args[0]["key"].startswith("INSTANCEDUNGEON")
                calls.append(call)
        assert found==constants,(path,found,constants)
        if names.get(path,"").startswith("OnScene"):
            # Do not overlook another content-key access or an unpaired register load.
            for pc,o in enumerate(ops):
                k=o[2] if o[0]=="LOADK" else o[3] if o[0]=="GETTABLE" else None
                if type(k) is str and (k.startswith("INSTANCEDUNGEON") or k in METHODS):
                    assert pc in used
        assert len(calls)<=1 and len(images)<=1
        if not calls:
            singles.extend(images)
            continue
        call,=calls
        if call["method"]==LOG:
            screen,=images
            assert screen["callPC"]<call["pc"]
            call["earlierScreen"]=screen
        else:
            assert not images and call["args"][1]["key"].startswith("UNLOCK_IMAGE")
        hints.append(call)
    return hints,singles,counts,nscenes


def examine():
    scope=read(H/"duty-service/scope.json")
    bindings=read(H/"duty-return/verified.json")["bindings"]
    prior={(b["quest"],b["sequence"]):b for b in bindings}
    assert len(scope)==len(prior)==len(bindings)==73
    assert {(r["quest"],r["seq"],r["cfc"]) for r in scope}=={
        (b["quest"],b["sequence"],b["cfc"]) for b in bindings}
    quests={r["quest"] for r in scope}
    assert len(quests)==62
    tables=parameters(quests)
    roots=read(H/"objective-args/sources.json")
    seqs={r["Column0"]:r["Column1"] for r in src.native("QuestSystemDefine",None).values()}
    refs={}
    with gzip.open(previous.branch.ROUTES,"rt",encoding="utf8") as f:
        for i,text in enumerate(f,1):
            ref=json.loads(text)
            q=ref["quest_id"]
            if q not in quests:continue
            assert q not in refs and ref["official_server_progression_verified"] is False
            refs[q]=(i,ref)
    assert set(refs)==quests
    ids={b["cfc"] for b in bindings}|{59}
    cf,clines,_=previous.terms.crosscheck("ContentFinderCondition",["Content","ContentLinkType","TerritoryType"],ids,
                                          "contentfindercondition_tc.jsonl.gz")
    index={row["Content"]:c for c,row in cf.items()}
    assert len(index)==len(ids)
    ic,ilines,_=previous.terms.crosscheck("InstanceContent",["ContentFinderCondition"],set(index),
                                          "instancecontent.jsonl.gz")
    for content,c in index.items():
        assert cf[c]["ContentLinkType"]==1 and ic[content]["ContentFinderCondition"]==c
    assert index[20004]==59 and cf[59]["TerritoryType"]==292
    results=[]
    standalone=[]
    totals=Counter()
    scenes=0
    image_ids=[]
    via=set()
    def screen(rec):
        x=rec.get("earlierScreen",rec)
        image_ids.append(x["args"][-1]["value"])
    for q in sorted(quests):
        meta=roots[str(q)]
        path=(previous.branch.ARCHIVE/meta["raw"]).resolve()
        assert (previous.branch.ARCHIVE/"raw/luac").resolve() in path.parents
        raw=path.read_bytes()
        rline,ref=refs[q]
        assert sha256(raw).hexdigest()==meta["sha256"] and meta["sha256"] in ref["callback_source_hashes"]
        table=tables[q]
        proto,rules=previous.director(raw,{k:v["value"] for k,v in table.items()},seqs)
        assert set(rules)=={b["sequence"] for b in bindings if b["quest"]==q}
        hints,singles,counts,nscenes=read_calls(raw,table,ref)
        totals.update(counts)
        scenes+=nscenes
        for call in singles:
            screen(call)
            standalone.append(dict(quest=q,call=call))
        for call in hints:
            screen(call)
            if call["viaRegister"]:via.add((q,call["scene"],call["pc"]))
            actual=call["args"][0]["value"]
            call["displayContent"]=actual
            call["displayCfc"]=index[actual]
            call["displayZone"]=cf[index[actual]]["TerritoryType"]
        mapped=set()
        for stage,binding in sorted(rules.items()):
            base=prior[q,stage]
            key=binding["constant"]
            content=binding["content"]
            c=index[content]
            assert (proto,binding["pc"],key,content,c,cf[c]["TerritoryType"],rline,meta["sha256"])==tuple(
                base[k] for k in ("function","pc","constant","content","cfc","instanceZone","r10Line","sha256"))
            route,=[entry["known_step_fields"]["DutyOptions"] for step in ref["steps"] if step["sequence"]==stage
                    for entry in step["remaining_consumers"] if "DutyOptions" in (entry.get("known_step_fields") or {})]
            assert route["ContentFinderConditionId"]==c and type(route["Enabled"]) is bool
            matching=[h for h in hints if h["displayContent"]==content]
            if matching:
                call,=matching
                assert call["args"][0]["key"]==key
                status="sameContent"
            elif len(rules)==1 and len(hints)==1:
                call,=hints
                status="differentContent"
            else:
                call=None
                status="noCall"
            if call:
                assert call["scene"] not in mapped
                mapped.add(call["scene"])
            results.append(dict(quest=q,stage=stage,cfc=c,content=content,zone=cf[c]["TerritoryType"],
                                status=status,director=dict(proto=proto,pc=binding["pc"],key=key,**table[key]),
                                raw=meta["raw"],sha256=meta["sha256"],routeLine=rline,routeEnabled=route["Enabled"],
                                message=call))
        assert len(mapped)==len(hints)
    assert via==REGISTER
    assert totals=={LOG:67,DISPLAY:5,IMAGE:68,DAWN:176} and scenes==2019
    assert [(r["quest"],r["call"]["scene"],r["call"]["args"][0]["value"]) for r in standalone]==[(69190,46,829)]
    assert len(image_ids)==len(set(image_ids))==73
    imgs,imlines,_=previous.terms.crosscheck("ScreenImage",["Image","Type","Jingle","Lang"],set(image_ids),
                                           "screenimage.jsonl.gz")
    summary=Counter(r["status"] for r in results)
    assert summary==dict(sameContent=71,differentContent=1,noCall=1)
    assert [(r["quest"],r["stage"],r["cfc"]) for r in results if r["status"]=="noCall"]==[(67881,8,60)]
    other,=[r for r in results if r["status"]=="differentContent"]
    assert (other["quest"],other["stage"],other["cfc"],other["message"]["displayCfc"])==(68025,2,243,59)
    assert sum(r["routeEnabled"] for r in results)==37
    return dict(baseline="e219edf",live=False,registered=False,quests=len(quests),scenes=scenes,summary=summary,
                methodCounts=totals,viaRegister=sorted(via),rows=results,unpairedScreens=standalone,
                cfcLines=clines,instanceLines=ilines,screenImages=imgs,screenLines=imlines,
                open=["dispatch","scene prerequisites","actual display","unlock state","admission"])


if __name__=="__main__":
    data=examine()
    (HERE/"verified.json").write_text(json.dumps(data,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    print(data["summary"],data["methodCounts"],data["viaRegister"])
