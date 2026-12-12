"""69190 post-duty contact. Read raw TC bytes in memory only. No client script execution."""
from collections import Counter
import gzip
from hashlib import sha256
import importlib.util
import json
import math
from pathlib import Path
import struct
import sys

HERE=Path(__file__).resolve().parent
W=HERE.parents[1]
H=W/"expansion-handoff"
Q=69190


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,H/path)
    obj=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


intro=load("intro","contact-duty-intro/verify.py")
post=load("post","duty-post-talk/collect_post.py")
rc=load("receivers","duty-receivers/verify.py")
from exdio import Exh,read_col,load_page
local=intro.local
p=post.p
u=p.src
rows=p.terms.rows
read=u.read
FIELD=[1030576,1030563,1030564,1030565,1030566,1030567,1030568]
CAST=[1028166,1026568,1026567,1026569,1027137,1026571,1026570]
SIDE=[7952797,7952798,7952799,7952806,7952815,7952817]


def text_rows(key):
    h=Exh(key)
    return {i:(read_col(h,b,0),read_col(h,b,1)) for pg,_ in h.pages for i,_,_,_,b in load_page(key,pg)[3]}


def raw_cast(b):
    """Resolve only CTAL identities and C048 track ownership. No extraction or timeline cache."""
    number=lambda pos:struct.unpack_from("<I",b,pos)[0]
    assert b[:4]==b"CUTB" and len(b)==618421
    actors={}
    speech=[]
    for j in range(number(8)):
        header=12+16*j
        at=header+8+number(header+8)
        section=b[header:header+4]
        if section==b"CTAL":
            base=at+number(at+8)
            for n in range(number(at+12)):
                a=base+number(base+4*n)
                if number(a)!=15:continue
                actor=number(a+4)
                if number(a+64) in CAST:
                    assert actor not in actors
                    actors[actor]=dict(npc=number(a+64),offset=a,layout=number(a+60),flags=number(a+56))
            continue
        if section!=b"CTTL":continue
        assert b[at:at+4]==b"TMLB"
        end=at+number(header+12)
        entries={}
        cursor=at+12
        for n in range(number(at+8)):
            tag=b[cursor:cursor+4]
            length=number(cursor+4)
            assert length>=8 and cursor+length<=end
            if tag in (b"TMAC",b"TMTR",b"C048"):
                ident=struct.unpack_from("<h",b,cursor+8)[0]
                assert ident not in entries
                entries[ident]=(tag,cursor)
            cursor+=length

        def refs(start,field):
            offset,size=struct.unpack_from("<ii",b,start+field)
            if size<=0:return ()
            where=start+8+offset
            assert at<=where<=end-2*size
            return struct.unpack_from(f"<{size}h",b,where)

        seen=set()
        for tag,a in entries.values():
            if tag!=b"TMAC":continue
            for track in refs(a,20):
                kind,tr=entries[track]
                assert kind==b"TMTR"
                for op in refs(tr,12):
                    if op not in entries or entries[op][0]!=b"C048":continue
                    assert op not in seen
                    seen.add(op)
                    line=entries[op][1]
                    start=line+8+struct.unpack_from("<i",b,line+44)[0]
                    assert at<=start<end
                    key=b[start:b.index(0,start,end)].decode("ascii")
                    speech.append((key,number(a+16),line,track))
        assert seen=={k for k,(tag,_) in entries.items() if tag==b"C048"}
    return actors,speech


def films(tab,scene,names):
    cut_rows=u.native("Cutscene",set(range(2064,2073)))
    levels=rows("TerritoryType",["Bg"])
    same={k for k,v in levels.items() if v["Bg"]==levels[844]["Bg"]}
    assert same=={844}
    mapping=[(s,j,o[3]) for s in range(48) for j,o in enumerate(scene(s))
             if o[0]=="GETTABLE" and str(o[3]).startswith("CUTSCENE")]
    assert [r[:2] for r in mapping]==[(23,5),(31,8),(35,15),(35,26),(35,35),(37,5),(37,14),(45,7),(45,16)]
    projections=[]
    for i,(s,pc,key) in enumerate(mapping):
        cid=tab[key]
        assert cid==2064+i and key==f"CUTSCENE{i}" and scene(s)[pc-1][3]=="PlayCutScene"
        doc=read(u.ROOT/f"data/story/cutscenes/{cid}.json")
        assert doc["cutb"]=="cut/"+cut_rows[cid]["Column0"]+".cutb"
        assert doc["playedByQuests"]==[Q] and doc["defines"]==[key]
        exarch=sorted({a["enpcId"] for line in doc["lines"]
                       if (a:=line.get("cutbSpeaker")) and a.get("name")=="水晶公"})
        projections.append(dict(scene=s,pc=pc,cut=cid,background=doc["level"],sameAs844=levels[844]["Bg"] in doc["level"],
                                projectedExarch=exarch))
    assert [x["cut"] for x in projections if x["sameAs844"]]==[2069]
    assert [x["cut"] for x in projections if x["projectedExarch"]]==[2065,2066,2067,2069]
    assert not any(o[0] in ("TEST","JMP","EQ") or o[3] in ("Talk","YesNo","CancelEventScene","QuestReward")
                   for o in scene(37))
    assert scene(35)[4:10]==[("SELF",4,1,"IsQuestCompleted"),("GETTABLE",6,0,"QUEST_01"),("CALL",4,3,2),
                             ("TEST",4,0,0),("JMP",0,10,0),("LOADK",3,1,0)]
    assert tab["QUEST_01"]==66031 and all(o[3]!="QUEST_01" for o in scene(37))
    doc=read(u.ROOT/"data/story/cutscenes/2069.json")
    path=(p.branch.ARCHIVE/doc["raw"]).resolve()
    assert (p.branch.ARCHIVE/"raw/cutb").resolve() in path.parents and path.suffix==".cutb"
    b=path.read_bytes()
    assert doc["bytes"]==len(b)
    actors,lines=raw_cast(b)
    projection={line["key"]:line["cutbSpeaker"] for line in doc["lines"]}
    voice={k:i for i,(k,v) in text_rows("cut_scene/050/VoiceMan_05005").items() if v}
    assert len(projection)==len(lines)==30 and {voice[l[0]] for l in lines}==set(range(444,474))
    audited=[]
    for key,actor,offset,track in lines:
        line=projection[key]
        record=actors[actor]
        assert line["enpcId"]==record["npc"] and int(line["actor"],16)==actor
        assert record["layout"]==0 and not record["flags"]&0x10000
        assert line["name"]==names[record["npc"]]["Singular"]
        audited.append(dict(textRow=voice[key],actor=hex(actor),npc=record["npc"],offset=offset,track=track))
    counts=Counter(x["npc"] for x in audited)
    assert [counts[k] for k in CAST]==[19,1,1,1,2,4,2]
    assert sorted(a["offset"] for a in actors.values() if a["npc"]==1028166)==[296440,296636]
    assert {x["actor"] for x in audited if x["npc"]==1028166}=={"0xff00000c"}
    return dict(comparison=projections,raw=doc["raw"],sha256=sha256(b).hexdigest(),
                actors={hex(k):v for k,v in actors.items()},lines=sorted(audited,key=lambda x:x["textRow"]),counts=counts)


def locations(levels):
    targets={844:dict(zip([7952827]+SIDE,FIELD)),351:{8035854:1031257},842:{7928426:1029800,7952845:0}}
    out={}
    hashes={}
    u32=local.u32
    for zone,row in rows("TerritoryType",["Bg"],set(targets)).items():
        path="bg/"+row["Bg"]
        lvb,_=local.archives.read(path+".lvb")
        hashes[path+".lvb"]=sha256(lvb).hexdigest()
        header=20+u32(lvb,32)
        base=header+u32(lvb,header)
        sets={u32(lvb,base+28*i+4):u32(lvb,base+28*i+16) for i in range(u32(lvb,header+4))}
        files=20+u32(lvb,40)
        key=path.rsplit("/",1)[0]+"/planevent.lgb"
        assert key in [local.cstr(lvb,files+u32(lvb,files+i*4)) for i in range(u32(lvb,44))]
        data,_=local.archives.read(key)
        hashes[key]=sha256(data).hexdigest()
        group,=local.parse(data,objects=True)["groups"]
        for layer in group["layers"]:
            for obj in layer.get("objects",[]):
                i=obj["id"]
                if i not in targets[zone]:continue
                at=obj["at"]
                npc=targets[zone][i]
                assert i not in out and obj["type"]==(8 if npc else 40)
                if npc:assert u32(data,at+48)==npc
                start=layer["at"]
                atset=start+u32(data,start+20)
                mode,off,count=struct.unpack_from("<3I",data,atset)
                include=[u32(data,atset+off+j*4) for j in range(count)]
                assert mode==1 and {sets[s] for s in include}=={zone}
                if zone==844:assert layer["id"]==245907 and include==[237408,254682]
                pos=struct.unpack_from("<3f",data,at+12)
                if i not in SIDE:
                    assert levels[i]["Object"]==npc and levels[i]["Territory"]==zone and levels[i]["Type"]==obj["type"]
                    assert math.dist(pos,intro.xyz(levels[i]))<.001
                out[i]=dict(zone=zone,npc=npc,offset=at,layer=layer["id"],include=include,hasLevel=i in levels,position=pos)
    assert len(out)==10 and not set(SIDE).intersection(levels)
    return dict(rows=out,sha256=hashes)


def reference(levels):
    with gzip.open(p.branch.ROUTES,"rt",encoding="utf8") as f:
        ref=json.loads(next(v for i,v in enumerate(f,1) if i==3655))
    assert ref["quest_id"]==Q and ref["official_server_progression_verified"] is False
    hints=[s for s in ref["steps"] if s["sequence"]>=9]
    assert [r["sequence"] for r in hints]==[9,11,255,255]
    attached=[]
    with gzip.open(local.R10,"rt",encoding="utf8") as f:
        for line,s in enumerate(f,1):
            if not 18629<=line<=18632:continue
            r=json.loads(s)
            step=r["step"]
            hint=hints[line-18629]
            assert r["quest_id"]==Q and r["sequence_value"]==hint["sequence"] and not r["runtime_verified"]
            assert hint["interaction"]==step["InteractionType"]
            if line==18629:
                assert step["DutyOptions"]==dict(ContentFinderConditionId=687,Enabled=False)
                continue
            level={18630:7952827,18631:4498853,18632:8035854}[line]
            assert [v.get("actor_id") for v in hint["remaining_consumers"] if v.get("actor_id")]==[levels[level]["Object"]]
            assert step["DataId"]==levels[level]["Object"] and step["TerritoryId"]==levels[level]["Territory"]
            assert math.dist(intro.xyz(step["Position"]),intro.xyz(levels[level]))<.05
            if line==18631:assert step["TargetTerritoryId"]==351 and step["TerritoryId"]==156
            attached.append(dict(line=line,stage=hint["sequence"],level=level,zone=step["TerritoryId"]))
    assert len(attached)==3
    return ref,attached

def verify():
    tc=u.native("Quest",{Q,69209})
    t=tc[Q]
    tab=u.params(t,"QuestParams",50,"ScriptArg")
    seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
    assert seqs["SEQ_FINISH"]==255 and "SEQ_0" not in seqs and "SEQ_0" not in tab
    levels=u.native("Level",set(SIDE)|{7952827,8035854,7928426,7952845,4498853})
    ref,hints=reference(levels)
    meta=read(H/"objective-args/sources.json")[str(Q)]
    path=(p.branch.ARCHIVE/meta["raw"]).resolve()
    assert (p.branch.ARCHIVE/"raw/luac").resolve() in path.parents
    raw=path.read_bytes()
    prior,=[r for r in read(H/"duty-post-talk/verified.json")["rows"] if r["quest"]==Q]
    assert prior["sha256"]==sha256(raw).hexdigest()==meta["sha256"] and meta["sha256"] in ref["callback_source_hashes"]
    assert prior["scene"]["number"]==37 and prior["scene"]["mode"]=="cutsceneOnly"
    reg,reward=rc.script(raw)
    scene=lambda i:u.instructions(reg[f"OnScene{i:05}"])
    _,duties=p.director(raw,tab,seqs)
    assert {k:v["content"] for k,v in duties.items()}=={7:67,9:20066}
    assert p.listener(t,ref,10,5020000)["slot"]==32 and tab["TERRITORYTYPE1"]==844
    texts=text_rows("quest/036/LucKmf111_03654")
    assert "觀星室" in texts[11][1] and "水晶公" in texts[34][1] and "塔塔露" in texts[35][1]
    assert "原初世界" in texts[12][1] and "石之家" in texts[12][1]
    assert [t[f"TodoParams[{i}].ToDoCompleteSeq"] for i in (10,11)]==[11,255]
    assert [t[f"TodoParams[{i}].ToDoLocation[0]"] for i in (10,11)]==[7952827,8035854]
    names=rows("ENpcResident",["Singular"],set(FIELD+CAST+[1031257,1029800]))
    npcdata=rows("ENpcBase",[f"ENpcData[{i}]" for i in range(32)],set(FIELD+CAST+[1031257]))
    assert Q not in npcdata[1028166].values() and Q in npcdata[1031257].values()
    assert t["TargetEnd"]==tab["ACTOR22"]==1031257
    assert tab["ACTOR23"]==1029800 and tab["POPRANGE3"]==7952845
    assert p.listener(t,ref,255,1031257)==dict(slot=41,end=11,accept=False,condition=True)
    assert p.listener(t,ref,255,1029800)["slot"]==42
    assert levels[4498853]["Object"]==2002881 and levels[4498853]["Type"]==45
    assert all(t[f"QuestListenerParams[{i}].Listener"]!=2002881 for i in range(64))
    contacts=[]
    for i,(npc,cast) in enumerate(zip(FIELD,CAST,strict=True)):
        assert names[npc]==names[cast] and names[npc]["Singular"]
        assert tab[f"ACTOR{15+i}"]==npc and Q in npcdata[npc].values()
        status=p.listener(t,ref,11,npc)
        assert status==dict(slot=34+i,end=(255 if i else 10),condition=True,accept=False)
        assert t[f"QuestListenerParams[{34+i}].VisibleBool"] is True
        if i:
            voice=["ALPHINAUD","ALISAIE","THANCRED","RYNE","YSHTOLA","URIANGER"][i-1]
            labels=[op[3] for op in scene(37+i) if op[0]=="GETTABLE" and str(op[3]).startswith("TEXT_")]
            assert len(labels)==3 and all("_"+voice+"_" in k and k in {x[0] for x in texts.values()} for k in labels)
            assert sum(o[0]=="SELF" and o[2:]==(2,"Talk") for o in scene(37+i))==3
        contacts.append(dict(npc=npc,name=names[npc]["Singular"],cast=cast,slot=34+i,
                             layout=([7952827]+SIDE)[i],candidate=37+i,objective=i==0))
    conditions={}
    for key,old,start in [("IsAcceptEvent","accept",383),("IsAnnounce","announce",329)]:
        branch=post.branch(reg[key],11,"ACTOR15",seqs,tab)
        assert branch==prior[old] and branch["prior"]["SEQ_0"]==5
        ops=u.instructions(reg[key])
        end=len(ops)-3
        for j in range(6):
            pc=start+6*j
            assert ops[pc:pc+6]==p.callbacks.plain(f"ACTOR{16+j}",key=="IsAcceptEvent",pc+6 if j<5 else end,end)
        finish=rc.endpoint(reg[key],seqs,tab,"ACTOR22")
        assert finish["stagePC"]==start+36 and finish["needsZero"]
        conditions[key]=dict(talk=branch,report=finish)
    assert [reward[k] for k in ("scene","rewardPC","completePC","skipPC")]==[44,639,645,670]
    assert scene(44)[215:220]==[("SELF",4,0,"Menu"),("GETTABLE",6,0,texts[140][0]),
            ("GETTABLE",7,0,texts[141][0]),("GETTABLE",8,0,texts[142][0]),("CALL",4,5,2)]
    assert scene(44)[262:264]==[("EQ",0,4,1),("JMP",0,282,0)] and scene(44)[281]==("JMP",0,315,0)
    assert [t[k] for k in ("GilReward","ExpFactor","ItemRewardType","QuestRewardOtherDisplay","OtherReward")]==[7500,20,1,9,0]
    detail=u.native("QuestRewardOther",{9})[9]
    assert detail["Column1"]=="？？？？"
    items=read(H/"quest-reward-items/quotes.json")[str(Q)]
    assert not items["optional"] and not items["open"]
    assert [(a["itemId"],a["count"],a["hq"]) for a in items["fixed"]]==[(23992,1,False),(27904,1,False)]
    assert [(t[f"Reward[{i}]"],t[f"ItemCountReward[{i}]"]) for i in range(7)]==[(23992,1),(27904,1)]+[(0,0)]*5
    assert not any(t[f"OptionalItemReward[{i}]"] for i in range(5))
    after=tc[69209]
    assert [after[k] for k in ("PreviousQuest[0]","PreviousQuest[1]","PreviousQuest[2]","PreviousQuestJoin",
                               "IssuerStart","IssuerLocation")]==[Q,0,0,1,1031257,8035854]
    assert 69209 in npcdata[1031257].values()
    return dict(baseline="ce2adf1",quest=Q,registered=False,live=False,raw=meta["raw"],sha256=meta["sha256"],
                candidates=contacts,callbacks=conditions,cut=films(tab,scene,names),levels=levels,layout=locations(levels),
                routeLine=3655,steps=hints,report=dict(npc=1031257,area=351,level=8035854,slot=41,menu=215,
                gil=7500,expFactor=20,itemIds=[23992,27904],otherDisplay=9,otherReward=0,**reward),
                nextCandidate=69209,open=["SEQ_0","selection","completion","transfer","reward persistence"])


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    result=verify()
    (HERE/"verified.json").write_text(json.dumps(result,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    print(len(result["candidates"]),len(result["cut"]["lines"]),result["cut"]["counts"],result["report"])
