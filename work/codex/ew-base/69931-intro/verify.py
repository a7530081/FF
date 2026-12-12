"""Read the TC tables and registered callback instructions only. No game code is executed."""
from hashlib import sha256
import importlib.util
from pathlib import Path
import gzip
import json
import struct
import sys

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
H=WORK/"expansion-handoff"
A,B=69931,69932
import math


def module(name,path):
    s=importlib.util.spec_from_file_location(name,WORK/path)
    m=importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


x=module("sources","sb-base/68005-intro/verify.py")
local=module("placement","hw-base/multi-talk-placements/collect.py")
c,u,read=x.c,x.u,x.read
GATES=("IsAcceptEvent","IsAnnounce")


# Only the two warp targets are LGB-only. Negative evidence is scoped to this TC Level snapshot.
WARP_ONLY={9024233,9021094}
OBJECTS={
 958:{
  8945439:(45,2012006,262840,720),9024233:(40,0,264213,1192),9024250:(8,1042017,264213,1512),
  8866741:(8,1037728,261682,9260),
  **{lid:(8,1039933+i,263017,101556+88*i) for i,lid in enumerate(
        (8951248,8951249,8951251,8951252,8951253,8951254,8951255,8951256,8951257))},
  **{lid:(8,1039942+i,263019,102876+88*i) for i,lid in enumerate(
        (8951263,8951266,8951267,8951268,8951657))},
  8951668:(45,2012112,263019,104196),8951690:(45,2012113,263019,105320),
  9024232:(40,0,263019,105708),9024249:(8,1042016,263019,106028)},
 1024:{9021094:(40,0,264223,256),8951700:(40,0,263042,1000),8951702:(8,1039969,263042,1320),
       8951707:(8,1039974,263042,1760),8951710:(45,2012116,263043,2096)}}


def layout(levels):
    assert not WARP_ONLY.intersection(levels)
    out={}
    num=local.u32
    for area,t in c.terms.rows("TerritoryType",["Bg"],set(OBJECTS)).items():
        base="bg/"+t["Bg"]
        lvb,_=local.archives.read(base+".lvb")
        header=20+num(lvb,32)
        first=header+num(lvb,header)
        sets={num(lvb,first+28*i+4):num(lvb,first+28*i+16) for i in range(num(lvb,header+4))}
        link={958:256750,1024:259312}[area]
        assert sets[link]==area
        name=base.rsplit("/",1)[0]+"/planevent.lgb"
        table=20+num(lvb,40)
        assert name in [local.cstr(lvb,table+num(lvb,table+4*i)) for i in range(num(lvb,44))]
        buf,_=local.archives.read(name)
        objs=[]
        for group in local.parse(buf,True)["groups"]:
            for layer in group["layers"]:
                ref=layer["at"]+num(buf,layer["at"]+20)
                for v in layer.get("objects",[]):
                    k=v["id"]
                    if k not in OBJECTS[area]:continue
                    kind,obj,lid,off=OBJECTS[area][k]
                    assert layer["id"]==lid and v["at"]==off
                    assert struct.unpack_from("<4I",buf,ref)==(1,12,1,link)
                    assert (num(buf,off),num(buf,off+4))==(kind,k)
                    if kind in (8,45):assert num(buf,off+48)==obj
                    if k in levels:
                        assert [levels[k][s] for s in ("Type","Object","Territory")]==[kind,obj,area]
                        xyz=struct.unpack_from("<3f",buf,off+12)
                        assert max(abs(levels[k][axis]-z) for axis,z in zip("XYZ",xyz))<0.01
                    else:assert k in WARP_ONLY and kind==40
                    objs.append(dict(instance=k,level=None if k in WARP_ONLY else k,type=kind,base=obj,layer=lid,offset=off))
        assert sorted(v["instance"] for v in objs)==sorted(OBJECTS[area])
        out[area]=dict(file=name,sha256=sha256(buf).hexdigest(),layerSet=link,objects=objs)
    assert set(out)==set(OBJECTS)
    return out


def cast(raw,ops,levels,t,ref):
    plan,=[v for v in u.iter_protos(u.parse(raw)) if v.path=="0.2"]
    names={v[2]:v[3] for v in u.instructions(plan) if v[0]=="SETTABLE" and v[1]==0}
    assert names["PLANDEF_INVIS_ACTOR0"]==1037728
    assert ops["OnScene00002"][3][3]=="InvisibleStandCharacter"
    assert ops["OnScene00002"][4][3]=="PLANDEF_INVIS_ACTOR0"
    out={}
    for stage,scene,binds,creates in [
        (0,2,[8951248,8951249,8951251,8951252,8951253,8951254,8951255,8951257],[1036118]),
        (1,11,[8951266,8951267,8951268],[1036118,1036118,1036119,1026571,1026569,1026570,1032779,1036120]),
        (3,24,[],[1036118,1036118,1036119,1026569,1026571,1026570,1032779,1036120,
                   1038076,1019559,1018980,1019567,1018979,1041946,1041947,1041948])]:
        a=ops[f"OnScene{scene:05d}"]
        bound=[(i,names[a[i+1][3]]) for i,r in enumerate(a) if r[3]=="BindCharacter"]
        created=[(i,names[a[i+1][3]]) for i,r in enumerate(a) if r[3]=="CreateCharacter"]
        assert [k for i,k in bound]==binds and [n for i,n in created]==creates
        slots=[]
        for j,(pc,key) in enumerate(bound):
            npc=levels[key]["Object"]
            slot=c.listener(t,ref,stage,npc)["slot"]
            assert slot==j+(11 if stage else 0)
            slots.append(dict(level=key,npc=npc,slot=slot,pc=pc))
        out[scene]=dict(bindings=slots,created=[dict(pc=i,npc=n) for i,n in created],
                        invisible=[1037728] if scene==2 else [])
    # Two long scenes access constants beyond index 255 through temporary registers.
    a=ops["OnScene00002"]
    assert a[1508:1511]==[("LOADK",15,"QuestAccepted",0),("SELF",13,0,15),("CALL",13,2,1)]
    assert a[981][3]=="Menu" and a[986]==("CALL",12,6,2)
    b=ops["OnScene00011"]
    assert b[275][3]=="Menu" and b[279]==("CALL",14,5,2)
    assert "PIPIN" in ops["OnScene00017"][12][3]
    assert ops["OnScene00023"]==[("RETURN",0,1,0)]
    a=ops["OnScene00024"]
    for pc,fn,key in [(1907,"ScreenImage","SCREENIMAGE_0"),(1918,"LogMessageContentOpen","INSTANCEDUNGEON0")]:
        assert a[pc:pc+5]==[("LOADK",21,fn,0),("SELF",19,0,21),("LOADK",21,key,0),
                            ("GETTABLE",21,0,21),("CALL",19,3,1)]
    assert not any(r[0]=="JMP" for r in a)
    return out


def guidance(t,ops,fs,tab,ref,levels,scene):
    assert tab["EOBJECT0"]==2012112 and tab["ACTOR14"]==1042016
    assert [t[f"TodoParams[2].ToDoLocation[{i}]"] for i in range(2)]==[8951668,9024249]
    assert [t[f"TodoParams[3].ToDoLocation[{i}]"] for i in range(2)]==[8951698,9024249]
    assert t["TodoParams[2].ToDoQty"]==t["TodoParams[3].ToDoQty"]==1
    assert c.listener(t,ref,3,2012112)["slot"]==20 and u.native("EObj",{2012112})[2012112]["Column9"]==A
    assert tab["EVENTACTION0"]==12 and u.native("EventAction",{12})[12]["Column0"]=="等待"
    assert not any("EVENTACTION0" in f.consts for f in fs.values())
    assert [r["remaining_consumers"][0]["actor_id"] for r in ref["steps"] if r["sequence"]==3]==[1042016,2012112]
    assert [c.listener(t,ref,i,1042016)["slot"] for i in (2,3,4,5,255)]==[19,21,39,41,43]
    a,b=(ops[k] for k in GATES)
    assert fs["IsAcceptEvent"].consts[260-256]==1
    for pc in (209,326,365):
        assert a[pc][3]=="ACTOR14" and a[pc+3][3]=="GetQuestUI8AL"
        assert a[pc+6:pc+11]==[("LT",1,7,260),("JMP",0,pc+9,0),("LOADBOOL",7,0,1),
                                ("LOADBOOL",7,1,0),("RETURN",7,2,0)]
    for pc in (209,321):
        assert b[pc][3]=="ACTOR14" and b[pc+3:pc+6]==[("LOADBOOL",7,1,0),("LOADBOOL",8,1,0),("RETURN",7,3,0)]
    assert b[337:343]==c.callbacks.plain("ACTOR14",False,399,399)
    assert b[352:358]==c.callbacks.plain("ACTOR14",False,358,399)
    guards=u.native("ENpcBase",{1042016,1042017})
    assert guards[1042016]["Column2"]==A
    assert [guards[1042017][f"Column{i}"] for i in (2,3,4)]==[1704147,131450,131465]
    dist=math.dist([levels[9024249][k] for k in "XYZ"],[levels[9024250][k] for k in "XYZ"])
    assert 0<dist<0.02
    warps=u.native("Warp",{131450,131465})
    reports=[]
    for s1,s2,warp,destination,area,default,mark,key in [
            (25,42,131465,9024233,958,598572,9024232,"Q3_000_206"),
            (44,46,131450,9021094,1024,598571,8951700,"Q5_000_321")]:
        sc=ops[f"OnScene{s1:05d}"]
        assert sc==ops[f"OnScene{s2:05d}"]
        assert sc[18][3]=="YesNo" and sc[19][3].endswith(key)
        assert sc[21:23]==[("EQ",0,3,True),("JMP",0,31,0)]
        assert sc[23][3]=="FadeOut" and sc[31]==("RETURN",3,2,0)
        row=warps[warp]
        assert [row[f"Column{i}"] for i in (0,1,2)]==[destination,area,default]
        for number in [s1,s2]:
            ask,=[v for v in scene[number] if v["method"]=="YesNo"]
            assert ask["textKey"]==sc[19][3] and ask["text"]==row["Column11"]
        assert mark in levels and destination not in levels
        assert tab["POPRANGE0" if area==958 else "POPRANGE1"]==mark
        reports.append(dict(sceneHints=[s1,s2],prompt=key,warp=warp,zone=area,defaultTalk=default,
                            warpInstance=destination,warpLevel=None,questRange=mark))
    return dict(actor=1042016,level=9024249,slots=[19,21,39,41,43],otherActor=1042017,otherLevel=9024250,
                separation=round(dist,6),possiblePrompts=reports,mandatory="OPEN",waitAction=12,actionDispatch="OPEN")


def completion(raw,t,fs,ops,tab,seqs,ref,d,levels):
    assert tab["SCREENIMAGE_0"]==997 and tab["TERRITORYTYPE1"]==1024
    _,result=c.director(raw,tab,seqs)
    assert result=={4:dict(pc=6,constant="INSTANCEDUNGEON0",content=80)}
    e,=[r for r in read(H/"duty-dawn-bindings/verified.json")["chains"] if r["quest"]==A]
    assert e["located"] and [e[k] for k in ("stage","cfc","content","slot","instanceZone","eobj",
        "handler","level","zone","arraySlot","guide")]==[4,785,80,23,969,2012113,854434,8951690,958,0,1900786]
    assert u.native("EObj",{2012113})[2012113]["Column9"]==854434
    f,=[s["remaining_consumers"][0]["known_step_fields"] for s in ref["steps"] if s["interaction"]=="Duty"]
    assert f["DutyOptions"]==dict(ContentFinderConditionId=785,Enabled=False)
    assert not any(s["sequence"]==5 for s in ref["steps"])
    for stage,event,slot,level,area in [(4,5010000,23,8951698,969),(5,5020000,40,8951699,1024)]:
        assert c.listener(t,ref,stage,event)["slot"]==slot
        assert [levels[level][k] for k in ("Type","Object","Territory")]==[51,0,area]
        assert t[f"TodoParams[{stage-1}].ToDoLocation[0]"]==level
    obj,=[r for r in read(H/"duty-objective-roles/verified.json")["rows"] if r["cfc"]==785]
    ids=[r["text"] for r in obj["objectives"]]
    assert ids==list(range(30500,30506)) and obj["candidate"]==[10285,13309] and obj["todo"]==32
    assert obj["binding"]==[A,4,80,969]
    assert ops["IsAcceptEvent"][338:361]==[
        ("GETTABLE",7,0,"SEQ_5"),("EQ",0,6,7),("JMP",0,377,0),
        ("GETTABLE",7,0,"BASE_ID_TERRITORY_TYPE"),("EQ",0,3,7),("JMP",0,365,0),
        ("GETTABLE",7,0,"OBJ_KIND_PC"),("EQ",0,2,7),("JMP",0,362,0),
        ("SELF",7,0,"GetCurrentTerritoryType"),("CALL",7,2,2),("GETTABLE",8,0,"TERRITORYTYPE1"),
        ("EQ",0,7,8),("JMP",0,433,0),("SELF",8,1,"GetQuestBitFlag8"),("MOVE",10,5,0),
        ("LOADK",11,1,0),("CALL",8,4,2),("EQ",1,8,False),("JMP",0,359,0),
        ("LOADBOOL",8,0,1),("LOADBOOL",8,1,0),("RETURN",8,2,0)]
    assert ops["IsAnnounce"][331:337]==c.callbacks.plain("BASE_ID_TERRITORY_TYPE",True,337,399)
    movie=ops["OnScene00043"]
    assert movie[9][3]=="PlayCutScene" and tab[movie[10][3]]==2638
    assert t["TargetEnd"]==tab["ACTOR31"]==1039969 and c.listener(t,ref,255,1039969)["slot"]==42
    assert t["TodoParams[5].ToDoLocation[0]"]==8951702 and x.links.targets(d["steps"][-1])==[1039969]
    ends={k:x.rc.endpoint(fs[k],seqs,tab,"ACTOR31") for k in GATES}
    assert [ends[k]["stagePC"] for k in GATES]==[377,343] and all(z["needsZero"] for z in ends.values())
    _,reward=x.rc.script(raw)
    assert [reward[k] for k in ("scene","rewardPC","completePC","skipPC")]==[45,30,36,48]
    assert ops["OnScene00045"][41][3]=="SystemTalk"
    assert d["rewards"]["gil"]==t["GilReward"]==3000
    assert not any(d["rewards"][k] for k in ("items","optionalItems","systemRewards"))
    return dict(entry=e,range=8951698,objectives=ids,candidate=obj["candidate"],screen=997,openScene=24,
                arrival=dict(stage=5,slot=40,range=8951699,area=1024,bitClear=1,sceneHint=43,movie=2638),
                report=dict(npc=1039969,area=1024,level=8951702,slot=42,conditions=ends,reward=reward,gil=3000))


def currents(t,ref,levels):
    field,=[s["remaining_consumers"][0]["known_step_fields"] for s in ref["steps"]
            if s["sequence"]==2 and s["interaction"]=="AttuneAetherCurrent"]
    assert [field[k] for k in ("TerritoryId","DataId","AetherCurrentId")]==[958,2012006,2818350]
    assert u.native("EObj",{2012006})[2012006]["Column9"]==2818350
    assert not any(t[f"QuestListenerParams[{j}].Listener"]==2012006 for j in range(64))
    dist=math.dist([levels[8945439][k] for k in "XYZ"],[field["Position"][k] for k in "XYZ"])
    assert dist<0.05
    native=u.native("AetherCurrent",{2818339,2818350})
    assert native[2818350]["Column0"]==0 and native[2818339]["Column0"]==A and t["OtherReward"]==2
    prior,=[r for r in read(H/"duty-aether/verified.json")["rows"] if r["quest"]==A]
    assert [prior[k] for k in ("receiverArea","current","zone","group","slot","required")]==[1024,2818339,958,22,0,9]
    group=c.terms.rows("AetherCurrentCompFlgSet",["Territory"]+[f"AetherCurrents[{i}]" for i in range(15)],{22})[22]
    ids=[group[f"AetherCurrents[{i}]"] for i in range(15)]
    assert group["Territory"]==958 and ids[0]==2818339 and 2818350 in ids and len([k for k in ids if k])==9
    return dict(area=958,group=22,needed=9,quest=2818339,field=2818350,fieldSlot=ids.index(2818350),
                fieldLevel=8945439,distance=round(dist,6),fieldRequired="OPEN")


def collect():
    defs={q["questId"]:q for fp in sorted(HERE.parent.glob("*definitions*/*definitions.patch"))
          for q in x.links.added_json(fp)["quests"] if q["questId"] in (A,B)}
    meta=read(H/"objective-args/sources.json")
    tc=u.native("Quest",{A,B})
    seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
    assert seqs["SEQ_FINISH"]==255 and "SEQ_0" not in seqs
    with gzip.open(c.branch.ROUTES,"rt",encoding="utf8") as fd:
        refs={r["quest_id"]:(i,r) for i,s in enumerate(fd,1) if (r:=json.loads(s))["quest_id"] in tc}
    levels=u.native("Level",{8951698,8951699}|{k for d in OBJECTS.values() for k in d},
                    {"Type","Object","Territory","X","Y","Z"})
    out={}
    for q,issuer,lid,sceneId,offerPC,acceptPC in [(A,1039940,8951256,2,3,1509),(B,1039974,8951707,1,0,69)]:
        t,d=tc[q],defs[q]
        assert not d["enabled"] and d["requirements"]["previous"]==[q-1]
        assert t["PreviousQuest[0]"]==q-1 and not t["PreviousQuest[1]"] and t["PreviousQuestJoin"]==1
        assert t["ClassJobLevel[0]"]==d["level"]==83 and t["ClassJobCategory0"]==142 and t["Expansion"]==4
        src=meta[str(q)]
        path=(x.ARCH/src["raw"]).resolve()
        assert (x.ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
        raw=path.read_bytes()
        line,ref=refs[q]
        assert line==q-65535 and not ref["official_server_progression_verified"]
        assert sha256(raw).hexdigest()==src["sha256"] in ref["callback_source_hashes"]
        assert any(r["interaction"]=="AcceptQuest" and r["remaining_consumers"][0]["actor_id"]==issuer for r in ref["steps"])
        fs=x.registered(raw)
        ops={k:u.instructions(f) for k,f in fs.items()}
        tab=u.params(t,"QuestParams",50,"ScriptArg")
        assert t["IssuerStart"]==tab["ACTOR0"]==issuer and t["IssuerLocation"]==lid
        assert x.links.targets(d["steps"][0])==[issuer] and ops["OnScene00000"][offerPC][3]=="QuestOffer"
        assert not any(t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==0 and
                       t[f"QuestListenerParams[{i}].Listener"]==issuer for i in range(64))
        gates={k:x.post.branch(fs[k],0,"ACTOR0",seqs,tab) for k in GATES}
        rec=out[q]=dict(raw=src["raw"],sha256=src["sha256"],r10Line=line,previous=q-1,issuer=issuer,slot=None,
                        level=lid,area=levels[lid]["Territory"],conditions=gates,offerPC=offerPC,
                        acceptScene=sceneId,acceptPC=acceptPC)
        if q==B:
            sc=ops["OnScene00001"]
            assert sc[69][3]=="QuestAccepted" and not any(v[3] in ("BindCharacter","CreateCharacter","Menu") for v in sc)
            assert not any(t[f"QuestListenerParams[{i}].Listener"]==1042017 for i in range(64))
            assert any(v["sequence"]==0 and v["interaction"]=="Interact" and
                       v["remaining_consumers"][0]["actor_id"]==1042017 for v in ref["steps"])
            assert c.listener(t,ref,0,1039969)["slot"]==0
            assert c.listener(t,ref,1,2012116)["slot"]==7 and t["TodoParams[0].ToDoLocation[0]"]==8951710
            assert u.native("EObj",{2012116})[2012116]["Column9"]==B
            rec["following"]=dict(eobj=2012116,slot=7,level=8951710,area=1024)
            continue
        assert [(r["seq"],r["type"]) for r in d["steps"]]==[
            (0,"accept"),(1,"talk"),(2,"talk"),(3,"unresolved"),(4,"unresolved"),(5,"unresolved"),(255,"report")]
        assert x.links.targets(d["steps"][3])==[1042016,2012112]
        assert c.listener(t,ref,255,1039974)["slot"]==48
        scene={s["scene"]:s["steps"] for s in read(WORK.parents[1]/"data/story/scenes/69931.json")["scenes"]}
        assert scene[2][368]["kind"]=="quest_accepted"
        assert [scene[24][i]["kind"] for i in (489,492)]==["screen_image","log_message"]
        rec["contacts"]=[]
        for stage,npc,key,level,slot,hint in [(1,1039942,"ACTOR9",8951263,8,11),
                 (2,1039946,"ACTOR13",8951657,14,17),(3,2012112,"EOBJECT0",8951668,20,24)]:
            assert tab[key]==npc and t[f"TodoParams[{stage-1}].ToDoLocation[0]"]==level
            assert c.listener(t,ref,stage,npc)["slot"]==slot
            assert npc in x.links.targets(d["steps"][stage])
            arms={k:x.post.branch(fs[k],stage,key,seqs,tab) for k in GATES}
            rec["contacts"].append(dict(stage=stage,target=npc,level=level,slot=slot,sceneHint=hint,conditions=arms))
        rec["casts"]=cast(raw,ops,levels,t,ref)
        rec["guidance"]=guidance(t,ops,fs,tab,ref,levels,scene)
        rec["duty"]=completion(raw,t,fs,ops,tab,seqs,ref,d,levels)
        rec["currents"]=currents(t,ref,levels)
    return dict(live=False,enabled=False,dispatch="OPEN",quests=out,layout=layout(levels))


if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    data=collect()
    (HERE/"verified.json").write_bytes((json.dumps(data,ensure_ascii=False,indent=2)+"\n").encode())
    a=data["quests"][A]
    print(list(data["quests"]),a["guidance"]["separation"],[len(c["created"]) for c in a["casts"].values()],
          a["currents"],a["duty"]["report"]["reward"]["scene"],data["dispatch"])
