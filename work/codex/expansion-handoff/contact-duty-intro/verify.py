"""Offline TC evidence for three quest introductions. No scripts from the client or R10 are run."""
import gzip
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import struct
import sys

HERE=Path(__file__).resolve().parent
H=HERE.parent
W=H.parent
sys.path.insert(0,str(H/"duty-return"))
import collect_pairs as prev
spec=importlib.util.spec_from_file_location("local",W/"hw-base/multi-talk-placements/collect.py")
local=importlib.util.module_from_spec(spec)
spec.loader.exec_module(local)
from exdio import Exh,load_page,read_col
src=prev.src
rows=prev.terms.rows
digest=lambda data:hashlib.sha256(data).hexdigest()
QS={67152,68025,68719}
# actor, layout, issuer territory, minimum level, duty stage, content, CFC, instance zone
ROUTES={67152:(1012638,5856632,398,53,3,20031,86,432),
        68025:(1019985,6836816,613,63,2,20046,243,674),
        68719:(1026823,7739100,829,70,1,64,611,1174)}
TODOS={67152:[10114652,5857750,5883632],68025:[6913924,6843141],68719:[7743821]}
LAYOUT={398:[5856632],462:[5857232,5857247],613:[6836816,6836817,6913792],621:[7739195],829:[7739100]}
xyz=lambda r:[r[k] for k in "XYZ"]


def layout(levels):
    result={}
    hashes={}
    u32=local.u32
    for z,row in rows("TerritoryType",["Bg"],set(LAYOUT)).items():
        path="bg/"+row["Bg"]
        lvb,_=local.archives.read(path+".lvb")
        hashes[path+".lvb"]=digest(lvb)
        assert lvb[:4]==b"LVB1" and lvb[12:16]==b"SCN1"
        header=20+u32(lvb,32)
        first=header+u32(lvb,header)
        sets={u32(lvb,first+28*i+4):u32(lvb,first+28*i+16) for i in range(u32(lvb,header+4))}
        table=20+u32(lvb,40)
        key=path.rsplit("/",1)[0]+"/planevent.lgb"
        assert key in [local.cstr(lvb,table+u32(lvb,table+4*i)) for i in range(u32(lvb,44))]
        data,_=local.archives.read(key)
        hashes[key]=digest(data)
        group,=local.parse(data,objects=True)["groups"]
        for layer in group["layers"]:
            for obj in layer.get("objects",[]):
                i=obj["id"]
                if i not in LAYOUT[z]:continue
                at=obj["at"]
                base=layer["at"]
                ref=base+u32(data,base+20)
                assert struct.unpack_from("<3I",data,ref)==(1,12,1)
                include=u32(data,ref+12)
                level=levels[i]
                assert sets[include]==z==level["Territory"] and i not in result
                assert (u32(data,at),u32(data,at+4))==(level["Type"],i)
                if level["Type"] in (8,45):assert u32(data,at+48)==level["Object"]
                pos=struct.unpack_from("<3f",data,at+12)
                assert math.dist(pos,xyz(level))<.001
                result[i]=dict(path=key,offset=at,layer=layer["id"],include=include,position=pos)
    assert set(result)==set().union(*LAYOUT.values())
    return dict(objects=result,sha256=hashes)


def journal(q,t):
    key="quest/"+t["Id"][-5:-2]+"/"+t["Id"]
    h=Exh(key)
    texts={}
    references=[]
    for page,_ in h.pages:
        records=load_page(key,page)[3]
        for i,_,_,_,body in records:
            if i not in (1,2,24,25,26):continue
            label=read_col(h,body,0)
            assert label.endswith(f"_TODO_{i-24:02}" if i>=24 else f"_SEQ_{i:02}")
            texts[i]=read_col(h,body,1)
            if q==68025 and i in (1,2,24):
                start=h.dsz+struct.unpack_from(">I",body,h.cols[1][1])[0]
                data=body[start:body.index(0,start)]
                token=bytes.fromhex("02280cff05454f626af6")+int(2007853).to_bytes(3,"big")+b"\x01\x03"
                assert data.count(token)==1
                references.append([i,data.index(token),2007853])
    anchors={67152:["骨頜族","供奉洞","羅波那"],68025:["調查","須佐之男"],68719:["國境防線基姆利特暗區"]}[q]
    for i,a in enumerate(anchors):assert a in texts[24+i]
    if q==68025:
        assert len(references)==3 and "須佐之男" in texts[2] and "任務搜尋器" in texts[2]
    return dict(sheet=key,todoRows=list(range(24,24+len(anchors))),eobjOffsets=references)


def guard(pc,reg,key,end):
    return [("GETTABLE",7,0,key),("EQ",0,reg,7),("JMP",0,pc+21,0),("LOADK",7,1,0),
            ("SELF",8,1,"GetQuestUI8AL"),("MOVE",10,5,0),("CALL",8,3,2),("LE",0,7,8),
            ("JMP",0,pc+11,0),("LOADBOOL",9,0,0),("RETURN",9,2,0),("SELF",9,1,"GetQuestBitFlag8"),
            ("MOVE",11,5,0),("LOADK",12,1,0),("CALL",9,4,2),("EQ",1,9,False),("JMP",0,pc+18,0),
            ("LOADBOOL",9,0,1),("LOADBOOL",9,1,0),("RETURN",9,2,0),("JMP",0,end,0)]


def callbacks(q,raw,table):
    fs={f.path:f for f in src.iter_protos(src.parse(raw))}
    funcs={}
    for f in fs.values():
        ops=src.instructions(f)
        for a,b in zip(ops,ops[1:]):
            if a[0]=="CLOSURE" and b[0]=="SETTABLE" and b[3]==a[1]:
                assert b[2] not in funcs
                funcs[b[2]]=src.instructions(fs[f"{f.path}.{a[2]}"])
    assert funcs["OnScene00000"][3:14]==[
        ("SELF",3,0,"QuestOffer"),("MOVE",5,2,0),("MOVE",6,1,0),("CALL",3,4,2),
        ("TEST",3,0,0),("JMP",0,12,0),("LOADK",3,1,0),("RETURN",3,2,0),
        ("JMP",0,14,0),("LOADK",3,0,0),("RETURN",3,2,0)]
    accepted,reg,n,pc={67152:(15,3,6,33),68025:(180,4,4,9),68719:(35,3,2,18)}[q]
    assert funcs["OnScene00001"][accepted:accepted+2]==[("SELF",reg,0,"QuestAccepted"),("CALL",reg,2,1)]
    assert funcs[f"OnScene{n:05}"][pc:pc+3]==[("SELF",3,0,"LogMessageContentOpen"),
                                        ("GETTABLE",5,0,"INSTANCEDUNGEON0"),("CALL",3,3,1)]
    if q==68025:
        assert funcs["OnScene00003"]==[("RETURN",0,1,0)]
        assert not any(o[0]=="GETTABLE" and o[3] in ("EOBJECT0","EVENTACTION0")
                       for ops in funcs.values() for o in ops)
    result={}
    stage=ROUTES[q][4]
    for key in ("IsAcceptEvent","IsAnnounce"):
        ops=funcs[key]
        accept=key=="IsAcceptEvent"
        end=len(ops)-3
        assert ops[:5]==prev.old.HEADER and ops[end:]==prev.old.FALSE_END
        if q==67152:
            p=38 if accept else 20
            assert ops[5:8]==[("GETTABLE",7,0,"SEQ_1"),("EQ",0,6,7),("JMP",0,p,0)]
            if accept:
                assert ops[8:32]==[("GETTABLE",7,0,"BASE_ID_TERRITORY_TYPE"),("EQ",0,3,7),("JMP",0,32,0),
                    ("GETTABLE",7,0,"OBJ_KIND_PC"),("EQ",0,2,7),("JMP",0,29,0),("SELF",7,0,"GetCurrentTerritoryType"),
                    ("CALL",7,2,2),("GETTABLE",8,0,"TERRITORYTYPE0"),("EQ",0,7,8),("JMP",0,end,0),
                    ("SELF",8,1,"GetQuestBitFlag8"),("MOVE",10,5,0),("LOADK",11,1,0),("CALL",8,4,2),
                    ("EQ",1,8,False),("JMP",0,26,0),("LOADBOOL",8,0,1),("LOADBOOL",8,1,0),("RETURN",8,2,0),
                    ("JMP",0,end,0),("LOADBOOL",7,1,0),("RETURN",7,2,0),("JMP",0,end,0)]
                assert ops[23][3] is False
            else:assert ops[8:14]==prev.callbacks.plain("BASE_ID_TERRITORY_TYPE",True,14,end)
            assert ops[p-6:p]==prev.callbacks.plain("ACTOR0",accept,end,end)
            duty=104 if accept else 86
            assert ops[p:p+3]==[("GETTABLE",7,0,"SEQ_2"),("EQ",0,6,7),("JMP",0,duty,0)]
            assert ops[p+3:p+24]==guard(p+3,4,"EVENTRANGE0",end) and ops[p+18][3] is False
            assert funcs["GetTodoArgs"][21]==("SELF",5,1,"GetQuestUI8AH")
            result[key]=dict(territoryPc=8,eventRangePc=p+3)
        else:
            assert ops[5:8]==[("GETTABLE",7,0,"SEQ_0"),("EQ",0,6,7),("JMP",0,35,0)]
            assert ops[8:29]==guard(8,3,"ACTOR0",end) and ops[23][3] is False
            assert ops[29:35]==prev.callbacks.plain("ACTOR1",accept or q==68719,end,end)
            duty=35
            result[key]=dict(symbol="SEQ_0",actorPc=8,alternatePc=29)
        assert ops[duty:duty+2]==[("GETTABLE",7,0,f"SEQ_{stage}"),("EQ",0,6,7)]
        after={67152:(167 if accept else 149),68025:44,68719:56}[q]
        assert ops[duty+2]==("JMP",0,after,0)
        jump=end if q==68025 else duty+9
        assert ops[duty+3:duty+9]==prev.callbacks.plain("BASE_ID_PLAYER",True,jump,end)
        result[key]["playerPc"]=duty+3
    return dict(branches=result,offer=[0,3],accepted=[1,accepted],message=[n,pc,table["INSTANCEDUNGEON0"]],
                messageMatchesDirector=table["INSTANCEDUNGEON0"]==ROUTES[q][5])

def hints(levels):
    refs={}
    with gzip.open(prev.branch.ROUTES,"rt",encoding="utf8") as f:
        for line,s in enumerate(f,1):
            if line in (1617,2490,3184):
                row=json.loads(s)
                q=row["quest_id"]
                assert q in QS and row["official_server_progression_verified"] is False
                refs[q]=(line,row)
    points={q:{} for q in QS}
    with gzip.open(local.R10,"rt",encoding="utf8") as f:
        for line,s in enumerate(f,1):
            row=json.loads(s)
            q=row["quest_id"]
            if q not in QS:continue
            seq=row["sequence_value"]
            if seq>ROUTES[q][4]:continue
            assert row["runtime_verified"] is False and row["client_waypoint_is_not_server_trigger_volume"] is True
            step=row["step"]
            r,=[x for x in refs[q][1]["steps"] if x["sequence"]==seq]
            hint,=r["remaining_consumers"]
            kind=step["InteractionType"]
            site=step["TerritoryId"]
            info=dict(line=line,interaction=kind,territory=site)
            if seq==0 or kind=="Interact":
                npc,i,z=ROUTES[q][:3] if seq==0 else (2007853,6913792,613)
                assert site==z and step["DataId"]==hint["actor_id"]==npc
                assert kind==("AcceptQuest" if seq==0 else "Interact")
                dist=math.dist(xyz(step["Position"]),xyz(levels[i]))
                assert dist<.1
                info.update(level=i,distanceToLevel=round(dist,5))
            elif kind=="WalkTo":
                assert q==67152 and seq in (1,2) and site==462 and hint["known_step_fields"]==step
                dist=math.dist(xyz(step["Position"]),xyz(levels[5857247]))
                assert (dist<levels[5857247]["Radius"])==(seq==1)
                info.update(distanceToEventRangeCenter=round(dist,5))
            else:
                assert kind=="Duty" and seq==ROUTES[q][4] and hint["known_step_fields"]==step
                assert site=={67152:462,68025:613,68719:829}[q]
                assert step["DutyOptions"]==dict(ContentFinderConditionId=ROUTES[q][6],Enabled=(q==68719))
                info.update(step["DutyOptions"])
            assert seq not in points[q]
            points[q][seq]=info
    for q in QS:assert set(points[q])==set(range(ROUTES[q][4]+1))
    return refs,points


def collect():
    seqs={r["Column0"]:r["Column1"] for r in src.native("QuestSystemDefine",None).values()}
    event=src.native("EventSystemDefine",None)
    assert [(event[i]["Column0"],event[i]["Column1"]) for i in (427,428,476)]==[
        ("BASE_ID_PLAYER",5010000),("BASE_ID_TERRITORY_TYPE",5020000),("OBJ_KIND_PC",1)]
    assert seqs["SEQ_OFFER"]==0 and "SEQ_0" not in seqs and all(seqs[f"SEQ_{i}"]==i for i in (1,2,3))
    assert all(r["Column0"]!="SEQ_0" for r in event.values())
    assert all(r[2]!="SEQ_0" for r in src.read(prev.branch.ARCHIVE/"tables/QuestDefineClient.json")["rows"])
    quests=src.native("Quest",QS)
    levels=src.native("Level",set().union(*LAYOUT.values(),*TODOS.values()))
    assert levels[5857247]["EventId"]==67152 and levels[5857247]["Radius"]==10
    for k,kind,base in [(5857247,49,5000000),(5857232,40,0),(6913792,45,2007853),
                         (6836817,8,1019986),(7739195,8,1026958)]:
        assert (levels[k]["Type"],levels[k]["Object"])==(kind,base)
    assert src.native("EObj",{2007853})[2007853]["Column9"]==68025
    assert src.native("EObjName",{2007853})[2007853]["Column0"]=="寶物殿的門"
    npc=rows("ENpcBase",[f"ENpcData[{j}]" for j in range(32)],{r[0] for r in ROUTES.values()})
    cfc,cpos,_=prev.terms.crosscheck("ContentFinderCondition",["Content","ContentLinkType","TerritoryType"],
                                       {59,86,243,611},"contentfindercondition_tc.jsonl.gz")
    ic,ipos,_=prev.terms.crosscheck("InstanceContent",["ContentFinderCondition"],
                                    {20004,20031,20046,64},"instancecontent.jsonl.gz")
    for index,(content,zone) in {59:(20004,292),86:(20031,432),243:(20046,674),611:(64,1174)}.items():
        assert cfc[index]==dict(Content=content,ContentLinkType=1,TerritoryType=zone)
        assert ic[content]["ContentFinderCondition"]==index
    assert "伊弗利特" in rows("ContentFinderCondition",["Name"],{59})[59]["Name"]
    refs,points=hints(levels)
    audit=src.read(H/"objective-args/sources.json")
    entries={r["quest"]:r for r in src.read(H/"duty-return/verified.json")["bindings"] if r["quest"] in QS}
    evidence=[]
    for q in sorted(QS):
        actor,i,z,minimum,stage,content,c,zone=ROUTES[q]
        t=quests[q]
        line,ref=refs[q]
        meta=audit[str(q)]
        path=(prev.branch.ARCHIVE/meta["raw"]).resolve()
        assert (prev.branch.ARCHIVE/"raw/luac").resolve() in path.parents
        raw=path.read_bytes()
        assert digest(raw)==meta["sha256"]==entries[q]["sha256"] and digest(raw) in ref["callback_source_hashes"]
        assert [entries[q][k] for k in ("sequence","content","cfc","instanceZone","r10Line")]==[stage,content,c,zone,line]
        table=src.params(t,"QuestParams",50,"ScriptArg")
        assert "SEQ_0" not in table and table["ACTOR0"]==actor and q in npc[actor].values()
        assert [t[k] for k in ("IssuerStart","IssuerLocation","PreviousQuest[0]","ClassJobLevel[0]","ClassJobCategory0")]==[
               actor,i,q-1,minimum,142]
        assert (levels[i]["Type"],levels[i]["Object"],levels[i]["Territory"])==(8,actor,z)
        for j,key in enumerate(TODOS[q]):
            assert [t[f"TodoParams[{j}].{field}"] for field in ("ToDoCompleteSeq","ToDoQty","ToDoLocation[0]")]==[j+1,1,key]
            assert (levels[key]["Type"],levels[key]["Object"])==(51,0)
            assert levels[key]["Territory"]==(zone if j+1==stage else points[q][j+1]["territory"])
        fn,admission=prev.director(raw,table,seqs)
        assert list(admission)==[stage] and admission[stage]["content"]==content
        assert admission[stage]["constant"]==entries[q]["constant"]
        listeners=[prev.listener(t,ref,stage,5010000)]
        if q==67152:
            assert [table[k] for k in ("TERRITORYTYPE0","POPRANGE0","EVENTRANGE0")]==[462,5857232,5857247]
            listeners.extend([prev.listener(t,ref,1,5020000),prev.listener(t,ref,2,5000000)])
            assert listeners[-1]["slot"]==2
            r,=[r for r in ref["raw_listeners"] if r["slot"]==2]
            assert (r["condition_type"],r["condition_value"])==(3,5857247)
            assert [t["QuestListenerParams[2]."+k] for k in ("ConditionType","ConditionValue")]==[3,5857247]
        else:
            assert table["ACTOR1"]==(1019986 if q==68025 else 1026958)
            listeners.append(prev.listener(t,ref,0,table["ACTOR1"]))
            if q==68025:
                assert (table["EOBJECT0"],table["EVENTACTION0"])==(2007853,53)
                listeners.append(prev.listener(t,ref,1,2007853))
                assert listeners[-1]["accept"] is False and listeners[-1]["condition"] is False
        evidence.append(dict(quest=q,raw=meta["raw"],sha256=digest(raw),r10Line=line,steps=points[q],
             actor=actor,issuerLevel=i,territory=z,previous=q-1,minimumLevel=minimum,category=142,
             journal=journal(q,t),todoLevels=TODOS[q],listeners=listeners,callbacks=callbacks(q,raw,table),
             duty=dict(stage=stage,constant=admission[stage]["constant"],content=content,cfc=c,instanceZone=zone)))
    return dict(baseline="4ddda22",registered=False,live=False,quests=evidence,levels=levels,layout=layout(levels),
                cfcLineOffset=cpos,icLineOffset=ipos,rejectedMessage=dict(quest=68025,scene=4,content=20004,cfc=59,zone=292),
                open=["SEQ_0","dispatch","door success","event volume","admission","live"])


if __name__=="__main__":
    result=collect()
    (HERE/"verified.json").write_text(json.dumps(result,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    print(dict(quests=len(result["quests"]),objects=len(result["layout"]["objects"]),
               steps=sum(len(q["steps"]) for q in result["quests"]),rejected=result["rejectedMessage"]))
