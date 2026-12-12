"""Read native subrows and raw SeStrings. R10 is corroboration only."""
from base64 import b64decode
from collections import Counter
from hashlib import sha256
import gzip
import json
from pathlib import Path
import struct
import sys

HERE=Path(__file__).resolve().parent
HAND=HERE.parent
sys.path.insert(0,str(HAND/"duty-return"))
import collect_pairs as source
from exdio import Exh,load_page

CAT=source.terms.R10/"legacy/r6/catalog"
read=source.src.read
FIELDS=["ContentTodo","ContentDirectorBattleTalk","InstanceContentTextDataObjectiveStart",
        "InstanceContentTextDataObjectiveEnd","BNpcBaseBoss","ContentFinderCondition"]


def archived(sheet,keys,suffix=""):
    meta=read(CAT/f"schema/{sheet}.json")
    assert sha256(Exh(sheet).raw).hexdigest()==meta["header_sha256"]
    with gzip.open(CAT/"data/rows"/(sheet.lower()+suffix+".jsonl.gz"),"rt",encoding="utf8") as f:
        for line,text in enumerate(f,1):
            r=json.loads(text)
            if r["row_id"] in keys:
                yield line,r


def subrows(sheet,keys):
    cols=sorted((v["original_index"],v["name"]) for v in read(CAT/f"schema/{sheet}.json")["fields"])
    assert [i for i,_ in cols]==list(range(5))
    names=[s for _,s in cols]
    tc=source.terms.rows(sheet,names,keys)
    out={k:[] for k in keys}
    for line,r in archived(sheet,keys):
        k,j=r["row_id"],r["subrow_id"]
        local=tc.pop((k,j))
        values=[local[s] for s in names]
        assert values==r["values"]
        out[k].append(dict(sub=j,values=values,line=line))
    assert not tc
    for rows in out.values():
        rows.sort(key=lambda r:r["sub"])
        assert rows and [r["sub"] for r in rows]==list(range(len(rows)))
    return out


def texts(keys):
    h=Exh("InstanceContentTextData")
    assert h.variant==1 and h.cols[0][0]==0
    raw={}
    for page,_ in h.pages:
        for key,off,_,_,body in load_page(h.sheet,page)[3]:
            if key not in keys:continue
            start=h.dsz+struct.unpack_from(">I",body,h.cols[0][1])[0]
            raw[key]=(off,body[start:body.index(0,start)])
    where={}
    for line,r in archived(h.sheet,keys,"_tc"):
        key=r["row_id"]
        s=r["values"][0]
        value=b64decode(s["raw_base64"],validate=True) if type(s)==dict else s.encode("utf8")
        assert raw[key]==(r["page_row_offset"],value)
        where[key]=[line,raw[key][0]]
    assert set(where)==keys
    return {k:b for k,(_,b) in raw.items()},where


def decode(raw):
    prefix="打倒".encode()
    if not raw.startswith(prefix):
        return "other",None,None
    payload=raw[len(prefix):]
    if b"\x02" not in payload:
        return "literal",payload.decode("utf8"),None
    # Only the bounded two-byte sheet lookup observed in these six entries.
    stem=b"\x02\x28\x0f\xff\x09BNpcName\xf2"
    if len(payload)==len(stem)+4 and payload.startswith(stem) and payload[-2:]==b"\x01\x03":
        return "lookup",None,int.from_bytes(payload[-4:-2],"big")
    return "unknown",None,None


def collect():
    roles=read(HAND/"duty-identity/verified.json")["rows"]
    duties={r["cfc"]:r for r in read(HAND/"duty-return/verified.json")["bindings"]}
    assert len(roles)==len(duties)==73
    ics,ic_loc,_=source.terms.crosscheck("InstanceContent",FIELDS,{r["instanceContent"] for r in roles},"instancecontent.jsonl.gz")
    tasks=subrows("ContentTodo",{x["ContentTodo"] for x in ics.values()}-{0})
    talk=subrows("ContentDirectorBattleTalk",{x["ContentDirectorBattleTalk"] for x in ics.values()}-{0})
    todo_ids={row["values"][1] for rows in tasks.values() for row in rows}
    talk_ids={row["values"][0] for rows in talk.values() for row in rows}-{0}
    assert not todo_ids & talk_ids
    raw,where=texts(todo_ids|talk_ids)
    names={p["nameId"] for r in roles for p in r["pairs"]}
    bases={p["baseId"] for r in roles for p in r["pairs"]}
    label,_,_=source.terms.crosscheck("BNpcName",["Singular"],names,"bnpcname_tc.jsonl.gz")
    models,_,_=source.terms.crosscheck("BNpcBase",["ModelChara","Rank"],bases,"bnpcbase.jsonl.gz")
    result=[]
    counts=Counter()
    for r in roles:
        cfc,ic=r["cfc"],r["instanceContent"]
        d=duties[cfc]
        x=ics[ic]
        assert x["ContentFinderCondition"]==cfc and d["content"]==ic and r["field13"]==x["BNpcBaseBoss"]
        low,high=(x[FIELDS[i]] for i in [2,3])
        todo=x["ContentTodo"]
        group=x["ContentDirectorBattleTalk"]
        text_rows=[]
        lines=[]
        for item in talk.get(group,[]):
            k=item["values"][0]
            relation="empty" if not k else "inside" if low<=k<=high else "outside"
            counts["dialogue_"+relation]+=1
            lines.append(dict(sub=item["sub"],text=k,rowLine=item["line"],source=where.get(k),scope=relation))
        for p in r["pairs"]:
            assert label[p["nameId"]]["Singular"]==p["tcName"]
            assert models[p["baseId"]]==dict(ModelChara=p["model"],Rank=p["rank"])
        for item in tasks.get(todo,[]):
            j=item["sub"]
            code,k,qty,order,flag=item["values"]
            assert (code,qty,order,flag)==(6,1,j,False) and low<=k<=high
            kind,literal,name_id=decode(raw[k])
            pairs=[[p["nameId"],p["baseId"]] for p in r["pairs"] if p["source"]=="global73"
                   and p["matchingRows"]>0 and ((kind=="lookup" and p["nameId"]==name_id)
                   or (kind=="literal" and p["tcName"]==literal))]
            if kind=="lookup":
                assert name_id in label
                counts["lookup"]+=1
            last=j==len(tasks[todo])-1
            if not last and kind=="literal":
                counts["intermediateDefeat"]+=1
                counts["intermediateMatch"]+=int(len(pairs)==1)
            text_rows.append(dict(sub=j,text=k,rowLine=item["line"],source=where[k],kind=kind,
                literal=literal,nameId=name_id,payload=raw[k].hex() if kind=="lookup" else None,pairs=pairs))
        candidate=None
        mode="noTodo"
        if text_rows:
            tail=text_rows[-1]
            if len(tail["pairs"])==1:
                candidate=tail["pairs"][0]
                mode=tail["kind"]
            else:
                mode="unresolved"
        counts["last_"+mode]+=1
        result.append(dict(cfc=cfc,ic=ic,instanceSource=ic_loc[ic],range=[low,high],field13=r["field13"],
                           binding=[r["quest"],d["sequence"],ic,r["territory"]],todo=todo,group=group,
                           objectives=text_rows,dialogue=lines,mode=mode,candidate=candidate))
    assert len(todo_ids)==175 and len(talk_ids)==289
    assert counts["last_lookup"]==6 and counts["last_literal"]==20
    return dict(registered=False,live=False,clearsProven=0,counts=counts,rows=result)
