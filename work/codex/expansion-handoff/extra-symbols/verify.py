"""Static 737-route intersection and three unregistered actor-list supplements.
Only the output file is written. Read indexed rows and decode, never run, quest bytecode.
"""
from pathlib import Path
import collections
import hashlib
import json
import struct
import sys

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[1]
REPO = WORK.parents[1]
DOWNLOAD = REPO.parent
EXD = DOWNLOAD / "FINAL FANTASY XIV TC/素材提取/named_tables/exd"
ARCHIVE = DOWNLOAD / "nj4h96/raw/luac"
SCHEMA = REPO / "state/test-work/story-schemas/04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml"
PRIOR = {70211:"ew-base/two-objects",70783:"dt-base/six-returns",70909:"dt-base/multi-talk"}
sys.dont_write_bytecode = True
sys.path.insert(0, str(REPO / "tools/story"))
import _msq_schema as sheets
from luab_decode import parse, iter_protos, decode_ins


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def definitions(keys):
    header = (EXD / "QuestDefineClient.exh").read_bytes()
    data = (EXD / "QuestDefineClient_0.exd").read_bytes()
    require(header[:4] == b"EXHF" and header[17] == 2 and data[:4] == b"EXDF","EXH/EXD variant")
    require(struct.unpack_from(">4H",header,6)==(8,2,1,1),"QuestDefineClient layout")
    require(struct.unpack_from(">4H",header,32)==(0,0,7,4),"symbol and uint32 columns")
    index_size, data_size = struct.unpack_from(">II",data,8)
    start = 32 + index_size
    require(index_size % 8 == 0 and start+data_size == len(data),"EXD sizes")
    result = {}
    for n,off in struct.iter_unpack(">II",data[32:start]):
        if n not in keys:
            continue
        require(n not in result and start <= off <= len(data)-6,("index",n))
        size,count = struct.unpack_from(">IH",data,off)
        body = data[off+6:off+6+size]
        pool = count*10
        require(0 < pool < size == len(body),("row",n))
        values,ids = {},set()
        for i in range(count):
            sid,delta,val = struct.unpack_from(">HII",body,10*i)
            at = pool+delta
            end = body.find(b"\0",at)
            require(sid not in ids and at < end and (at==pool or body[at-1]==0),("subrow",n,i))
            ids.add(sid)
            symbol = body[at:end].decode("ascii")
            require(symbol not in values,("duplicate key",n,symbol))
            values[symbol] = dict(subrow=sid,value=val,reads=[])
        result[n] = dict(offset=off,subrows=count,symbols=values)
    return result,dict(exh=sha(header),exd=sha(data))


class SingleRows:
    """Read one row via the page index. Never scan a full Quest or Level page."""
    def __init__(self,name,schema=None):
        self.name=name
        self.fixed,self.cols,self.pages,_=sheets.named_columns(EXD,name,schema)
        self.cache={}

    def get(self,n):
        page=max(p for p in self.pages if p<=n)
        path=EXD/f"{self.name}_{page}_tc.exd"
        if not path.is_file():
            path=EXD/f"{self.name}_{page}.exd"
        with path.open("rb") as fd:
            if page not in self.cache:
                head=fd.read(32)
                require(head[:4]==b"EXDF",path.name)
                size=struct.unpack_from(">I",head,8)[0]
                require(size%8==0 and size<=path.stat().st_size-32,path.name)
                self.cache[page]=dict(struct.iter_unpack(">II",fd.read(size)))
            fd.seek(self.cache[page][n])
            size,count=struct.unpack(">IH",fd.read(6))
            require(count==1 and self.fixed<=size<1000000,(self.name,n))
            data=fd.read(size)
            require(len(data)==size,(self.name,n,"truncated"))
            return data

    def fields(self,n,prefixes):
        data=self.get(n)
        out={}
        for key,kind,off,_ in self.cols:
            if not key.startswith(prefixes):
                continue
            if kind==0:
                p=self.fixed+struct.unpack_from(">I",data,off)[0]
                out[key]=data[p:data.index(b"\0",p)].decode("ascii")
            elif kind in sheets.FORMATS:
                out[key]=struct.unpack_from(sheets.FORMATS[kind],data,off)[0]
        return out


def instructions(fn):
    out=[]
    for word in fn.code:
        op,a,b,c=decode_ins(word)
        if op in ("GETTABLE","SETTABLE","SELF","EQ"):
            b=fn.consts[b-256] if b>=256 else b
            c=fn.consts[c-256] if c>=256 else c
        if op=="LOADK":
            b=fn.consts[b]
        out.append((op,a,b,c))
    return out


def callbacks(meta):
    source=(ARCHIVE.parents[1]/meta["raw"]).resolve()
    require(ARCHIVE.resolve() in source.parents and source.suffix==".luac" and source.stat().st_size<2000000,"script path")
    blob=source.read_bytes()
    require(sha(blob)==meta["sha256"],"callback digest")
    functions={fn.path:fn for fn in iter_protos(parse(blob))}
    registered={}
    for fn in functions.values():
        code=instructions(fn)
        for a,b in zip(code,code[1:]):
            if a[0]=="CLOSURE" and b[0]=="SETTABLE" and b[1]==0 and b[3]==a[1]:
                registered[b[2]]=instructions(functions[f"{fn.path}.{a[2]}"])
    return registered


def supplement(n,entry,q,params,code,levels,npcs):
    path=WORK/PRIOR[n]/"verified.json"
    old=load(path)
    plan,=[p for p in old["plans"] if p["Id"]==n]
    require(not old["live"] and not old["registered"] and plan["Sha"]==entry["scriptSha256"],("previous",n))
    updates=[]
    supplemental=entry["symbols"]
    for step in plan["Steps"]:
        stage=step["Stage"]
        expected=step.get("Missing",[])
        if n==70909 and stage==255:
            expected=[f"15/{pc}/CreateCharacter/{symbol}" for pc,symbol in old["placements"][str(n)]["unresolved"]]
        if not expected:
            continue
        found,trace,prior_bound,prior_made,bound,made=[],[],[],[],[],[]
        for scene in step["Scenes"]:
            ops=code[f"OnScene{scene:05d}"]
            for pc,op in enumerate(ops):
                method=op[3]
                if op[0]!="SELF" or method not in ("BindCharacter","CreateCharacter"):
                    continue
                arg=ops[pc+1]
                require(arg[:3]==("GETTABLE",op[1]+2,0),(n,scene,pc,"argument"))
                call=ops[pc+(2 if method=="BindCharacter" else 5)]
                require(call[:2]==("CALL",op[1]),(n,scene,pc,"call"))
                symbol=arg[3]
                added=symbol in supplemental
                if added:
                    val=supplemental[symbol]["value"]
                    found.append(f"{scene}/{pc}/{symbol}" if n==70783 else f"{scene}/{pc}/{method}/{symbol}")
                else:
                    val=params[symbol]
                trace.append(dict(scene=scene,pc=pc,method=method,key=symbol,value=val,added=added))
                if method=="CreateCharacter":
                    npcs.get(val)
                    made.append(val)
                    if not added:
                        prior_made.append(val)
                else:
                    l=levels.fields(val,("Type","Object","Territory"))
                    require((l["Type"],l["Territory"])==(8,step["Actor"]["Area"]),(n,scene,symbol,"placement"))
                    npc=l["Object"]
                    slot,=[i for i in range(64) if q[f"QuestListenerParams[{i}].Listener"]==npc and
                           q[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
                    actor=dict(Npc=npc,Level=val,Area=l["Territory"],Slot=slot)
                    bound.append(actor)
                    if not added:
                        prior_bound.append(actor)
        require(found==expected,(n,stage,found,expected))
        require(prior_bound==step["Bound"] and prior_made==step["Made"],(n,stage,"existing cast changed"))
        updates.append(dict(stage=stage,scenes=step["Scenes"],resolved=found,trace=trace,Bound=bound,Made=made))
    require(sum(len(x["resolved"]) for x in updates)=={70211:4,70783:11,70909:5}[n],("missing calls",n))
    return dict(quest=n,enabled=False,previous=path.relative_to(WORK).as_posix(),previousBase=old["base"],
                previousSha256=sha(path.read_bytes()),steps=updates)


def collect():
    eras={r["id"]:era for era in ("hw","sb","shb","ew","dt") for r in load(WORK/f"{era}-base/routes/main.json")}
    require(len(eras)==737,"MSQ inventory changed")
    rows,digests=definitions(eras)
    require(len(rows)==43 and sum(v["subrows"] for v in rows.values())==480,"intersection changed")
    archives=load(HERE.parent/"objective-args/sources.json")
    quests=SingleRows("Quest",SCHEMA)
    levels=SingleRows("Level",REPO/"tools/engine_route/town_schemas/Level.yml")
    npcs=SingleRows("ENpcBase")
    proposals={}
    for n,entry in rows.items():
        q=quests.fields(n,("QuestParams[","QuestListenerParams["))
        params={q[f"QuestParams[{i}].ScriptInstruction"]:q[f"QuestParams[{i}].ScriptArg"] for i in range(50)}
        extra=entry["symbols"]
        require(not (set(extra)&set(params)),(n,"overlapping keys"))
        meta=archives[str(n)]
        entry.update(era=eras[n],scriptSha256=meta["sha256"])
        code=callbacks(meta)
        for name,ops in code.items():
            for pc,op in enumerate(ops):
                if op[0]=="GETTABLE" and op[3] in extra:
                    extra[op[3]]["reads"].append(dict(callback=name,pc=pc))
        if n in PRIOR:
            proposals[n]=supplement(n,entry,q,params,code,levels,npcs)
    observed=sum(bool(item["reads"]) for row in rows.values() for item in row["symbols"].values())
    require(observed==444 and set(proposals)==set(PRIOR),"callback coverage changed")
    return dict(total=len(eras),matched=len(rows),counts=dict(collections.Counter(r["era"] for r in rows.values())),
                symbols=480,directReadSymbols=observed,source="named_tables/exd/QuestDefineClient_0.exd",
                hashes=digests,intersection=rows,proposals=proposals,enabled=False,live=False,replayed=False,
                open=["host-actor-confirmation","scene-order","spawn-timing","item-consumption","integrated-replay"])


if __name__=="__main__":
    result=collect()
    (HERE/"verified.json").write_text(json.dumps(result,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result["matched"],result["symbols"],result["directReadSymbols"],sorted(result["proposals"]))
