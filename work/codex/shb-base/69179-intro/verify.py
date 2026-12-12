"""69179 and 69180 static evidence only. Do not dispatch scenes or execute game bytecode."""
import gzip
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import struct
import sys

HERE=Path(__file__).resolve().parent
H=HERE.parents[1]/"expansion-handoff"
sys.dont_write_bytecode=True
A,B=69179,69180


def module(name,p):
    spec=importlib.util.spec_from_file_location(name,p)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


old=module("board",H.parent/"sb-base/68005-intro/verify.py")
local=module("layout",HERE.parents[1]/"hw-base/multi-talk-placements/collect.py")
c,u,links,rc,post,read,ARCH=old.c,old.u,old.links,old.rc,old.post,old.read,old.ARCH

GATES=("IsAcceptEvent","IsAnnounce")
OBJECTS={
    814:{7935271:(8,1030294,243746,63080),7935272:(8,1030295,243746,63168),
         7936234:(8,1030297,243987,63924),7936235:(8,1030298,243987,64012),
         7936236:(8,1030299,243987,64100),7936237:(8,1030300,243987,64188),
         7936238:(8,1030301,243987,64276),7936240:(8,1030302,243987,64364),
         7936242:(8,1030320,243987,64452),7952706:(45,2010233,243987,64540)},
    880:{7955846:(45,2010234,246009,548),7955854:(8,1030303,246009,1376)},
    819:{7788933:(8,1027231,238410,30044),7789110:(8,1027224,236166,8824)}}
RANGES={7955946:822,9941946:880,7955940:846}


def layout(levels):
    out={}
    num=local.u32
    for area,t in c.terms.rows("TerritoryType",["Bg"],set(OBJECTS)).items():
        base="bg/"+t["Bg"]
        lvb,_=local.archives.read(base+".lvb")
        header=20+num(lvb,32)
        first=header+num(lvb,header)
        sets={num(lvb,first+28*i+4):num(lvb,first+28*i+16) for i in range(num(lvb,header+4))}
        link={814:[154377],880:[242434],819:[151951]}[area]
        assert all(sets[i]==area for i in link)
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
                    if area==880 and v["type"]==8:assert num(buf,v["at"]+48)!=1030320
                    if k not in OBJECTS[area]:continue
                    kind,obj,lid,off=OBJECTS[area][k]
                    assert layer["id"]==lid and v["at"]==off
                    assert struct.unpack_from("<3I",buf,ref)==(1,12,len(link))
                    assert [num(buf,ref+12+4*i) for i in range(len(link))]==link
                    assert (num(buf,off),num(buf,off+4),num(buf,off+48))==(kind,k,obj)
                    assert [levels[k][x] for x in ("Type","Object","Territory")]==[kind,obj,area]
                    xyz=struct.unpack_from("<3f",buf,off+12)
                    assert max(abs(levels[k][axis]-x) for axis,x in zip("XYZ",xyz))<0.01
                    objs.append(dict(level=k,type=kind,base=obj,layer=lid,offset=off))
        assert sorted(v["level"] for v in objs)==sorted(OBJECTS[area])
        out[area]=dict(file=name,sha256=sha256(buf).hexdigest(),set=link,objects=objs)
    assert set(out)==set(OBJECTS)
    return out


def extract():
    defs={q["questId"]:q for fp in sorted(HERE.parent.glob("*definitions*/*definitions.patch"))
          for q in links.added_json(fp)["quests"] if q["questId"] in (A,B)}
    tc=u.native("Quest",{A,B})
    seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
    assert seqs["SEQ_FINISH"]==255 and "SEQ_0" not in seqs
    meta=read(H/"objective-args/sources.json")
    with gzip.open(c.branch.ROUTES,"rt",encoding="utf8") as fd:
        refs={r["quest_id"]:(i,r) for i,s in enumerate(fd,1) if (r:=json.loads(s))["quest_id"] in tc}
    levels=u.native("Level",set(RANGES)|{k for d in OBJECTS.values() for k in d},
                    {"Type","Object","Territory","X","Y","Z"})
    for lid,area in RANGES.items():
        assert [levels[lid][k] for k in ("Type","Object","Territory")]==[51,0,area]
    quests={}
    for q,prev,start,base,accepted in [(A,[69178],7935272,1030295,72),(B,[A],7788933,1027231,55)]:
        t,d=tc[q],defs[q]
        line,ref=refs[q]
        assert not d["enabled"] and t["ClassJobCategory0"]==d["requirements"]["categoryId"]==142
        assert t["Expansion"]==3 and t["ClassJobLevel[0]"]==d["level"]==79
        assert [t[f"PreviousQuest[{i}]"] for i in range(3)]==prev+[0]*(3-len(prev))
        assert t["PreviousQuestJoin"]==1 and d["requirements"]["previous"]==prev
        assert d["requirements"]["previousJoin"]=="all"
        assert (t["IssuerStart"],t["IssuerLocation"])==(base,start) and links.targets(d["steps"][0])==[base]
        assert not any(t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==0 and
                       t[f"QuestListenerParams[{i}].Listener"]==base for i in range(64))
        assert not ref["official_server_progression_verified"]
        assert any(v["sequence"]==0 and v["interaction"]=="AcceptQuest" and
                   v["remaining_consumers"][0]["actor_id"]==base for v in ref["steps"])
        src=meta[str(q)]
        path=(ARCH/src["raw"]).resolve()
        assert (ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
        raw=path.read_bytes()
        assert sha256(raw).hexdigest()==src["sha256"] in ref["callback_source_hashes"]
        fs=old.registered(raw)
        code={k:u.instructions(f) for k,f in fs.items()}
        tab=u.params(t,"QuestParams",50,"ScriptArg")
        assert tab["ACTOR0"]==base and "SEQ_0" not in tab
        off=3
        assert code["OnScene00000"][off:off+11]==[
            ("SELF",3,0,"QuestOffer"),("MOVE",5,2,0),("MOVE",6,1,0),("CALL",3,4,2),
            ("TEST",3,0,0),("JMP",0,off+9,0),("LOADK",3,1,0),("RETURN",3,2,0),("JMP",0,off+11,0),
            ("LOADK",3,0,0),("RETURN",3,2,0)]
        assert code["OnScene00001"][accepted][3]=="QuestAccepted"
        info=quests[q]=dict(issuer=base,level=start,area=levels[start]["Territory"],slot=None,
                            previous=prev,raw=src["raw"],sha256=src["sha256"],r10Line=line,
                            offerPC=off,acceptedPC=accepted)
        if q==B:
            for k in GATES:
                pos=5
                labels=[]
                assert code[k][:5]==c.old.HEADER
                while pair:=c.old.selector(code[k],pos,6):
                    label,pos=pair
                    labels.append(label)
                assert labels==["SEQ_2","SEQ_3","SEQ_FINISH"] and code[k][pos:]==c.old.FALSE_END
                assert not {"SEQ_0","SEQ_1"}.intersection(fs[k].consts)
            assert c.listener(t,ref,1,1027224)["slot"]==0
            assert not t["QuestListenerParams[0].VisibleBool"]
            assert links.targets(d["steps"][1])==[1027224] and t["TodoParams[0].ToDoLocation[0]"]==7789110
            assert not any(v[3] in ("BindCharacter","CreateCharacter","Menu","CancelEventScene") for v in code["OnScene00001"])
            info["following"]=dict(level=7789110,npc=1027224,slot=0,area=819,visible=False)
            info["noGateStages"]=[0,1]
            continue
        info["contacts"]=contacts(t,d,ref,tab,fs,code,seqs,levels)
        info["duties"]=duties(t,d,ref,tab,raw,code,seqs)
        info["arrival"]=arrival(t,ref,tab,fs,code)
        info["report"]=report(t,d,ref,tab,raw,fs,code,seqs)
    return dict(quests=quests,layout=layout(levels),dispatch="OPEN",live=False,enabled=False)


def contacts(t,d,ref,tab,fs,code,seqs,levels):
    steps=[]
    for stage,npc,lid,slot,actor in [(0,1030295,7935272,None,"ACTOR0"),(1,1030294,7935271,2,"ACTOR1"),
                                     (2,1030302,7936240,5,"ACTOR3")]:
        assert tab[actor]==npc and levels[lid]["Object"]==npc and levels[lid]["Territory"]==814
        if stage:
            assert c.listener(t,ref,stage,npc)["slot"]==slot
            step=d["steps"][stage]
            assert step["type"]=="talk" and links.targets(step)==[npc]
            assert t[f"TodoParams[{stage-1}].ToDoLocation[0]"]==lid==step["areaRows"][0]["rows"][0]
            assert any(v["sequence"]==stage and v["interaction"]=="Interact" and
                       v["remaining_consumers"][0]["actor_id"]==npc for v in ref["steps"])
        conditions={k:post.branch(fs[k],stage,actor,seqs,tab) for k in GATES}
        steps.append(dict(stage=stage,level=lid,area=814,npc=npc,slot=slot,conditions=conditions))
    for stage,scene,expected in [
            (0,1,[(0,7935271,0)]),
            (2,8,[(0,7936234,6),(10,7936235,7),(20,7936237,9),(30,7936238,10),(35,7936236,8)])]:
        a=code[f"OnScene{scene:05d}"]
        assert [i for i,v in enumerate(a) if v[3]=="BindCharacter"]==[e[0] for e in expected]
        bindings=[]
        for pc,lid,slot in expected:
            npc=levels[lid]["Object"]
            assert a[pc+1][3].startswith("BIND_ACTOR_") and tab[a[pc+1][3]]==lid
            assert c.listener(t,ref,stage,npc)["slot"]==slot
            bindings.append(dict(pc=pc,npc=npc,level=lid,slot=slot))
        steps[stage].update(sceneHint=scene,bindings=bindings)
    a=code["OnScene00004"]
    assert a[20][3]=="Menu" and [v[3].split("_")[-1] for v in a[22:24]]==["001","002"]
    assert a[24:27]==[("CALL",3,5,2),("EQ",0,3,1),("JMP",0,51,0)]
    assert a[50]==("JMP",0,64,0) and a[62:]==[("SELF",4,0,"CancelEventScene"),("CALL",4,2,1),("RETURN",0,1,0)]
    movie=code["OnScene00005"]
    assert movie[4][3]=="PlayCutScene" and tab[movie[5][3]]==2049
    steps[1].update(sceneHint=4,menuPC=20,continueValue=1,cancelPC=62,movieHint=[5,2049])
    a=code["OnScene00008"]
    assert a[438][3]=="Menu" and [v[3].split("_")[-1] for v in a[440:443]]==["001","002","003"]
    assert a[443:445]==[("CALL",8,6,2),("EQ",0,8,1)] and a[461]==("EQ",0,8,2)
    assert [(i,v[2]) for i,v in enumerate(a) if v[0]=='JMP']==[(445,461),(460,488),(462,476),(475,488)]
    assert [i for i,v in enumerate(a) if v[0]=="RETURN"]==[701]
    assert not any(v[3]=="CancelEventScene" for v in a)
    steps[2].update(menuPC=438,options=3,joinPC=488)
    return steps


def duties(t,d,ref,tab,raw,code,seqs):
    _,pairs=c.director(raw,tab,seqs)
    assert pairs=={3:dict(pc=6,constant="INSTANCEDUNGEON0",content=70),
                   5:dict(pc=28,constant="INSTANCEDUNGEON1",content=20064)}
    entries=[r for r in read(H/"duty-dawn-bindings/verified.json")["chains"] if r["quest"]==A]
    roles=read(H/"duty-objective-roles/verified.json")["rows"]
    assert len(entries)==2 and not any(v["sequence"]==4 for v in ref["steps"])
    for stage,lid,slot in [(3,7955946,14),(4,9941946,24),(5,7955940,26)]:
        s=d["steps"][stage]
        assert s["type"]=="unresolved" and s["areaRows"][0]["rows"]==[lid]
        assert links.targets(s)==([] if stage==3 else [1030320])
        assert t[f"TodoParams[{stage-1}].ToDoLocation[0]"]==lid
        assert c.listener(t,ref,stage,5020000 if stage==4 else 5010000)["slot"]==slot
    result=[]
    for stage,cfc,content,slot,instance,obj,handler,lid,area,guide,scene,screen,imgPC,openPC,rangeId in [
            (3,659,70,14,822,2010233,853908,7952706,814,1900749,8,746,673,681,7955946),
            (5,666,20064,26,846,2010234,853909,7955846,880,1900753,27,753,6,12,7955940)]:
        entry,=[v for v in entries if v["stage"]==stage]
        assert entry["located"] and [entry[k] for k in ("cfc","content","slot","instanceZone","eobj",
            "handler","level","zone","arraySlot","guide")]==[cfc,content,slot,instance,obj,handler,lid,area,0,guide]
        assert u.native("EObj",{obj})[obj]["Column9"]==handler
        hint,=[v for v in ref["steps"] if v["sequence"]==stage and v["interaction"]=="Duty"]
        fields=hint["remaining_consumers"][0]["known_step_fields"]
        assert fields["DutyOptions"]["ContentFinderConditionId"]==cfc and fields["TerritoryId"]==area
        assert fields["DutyOptions"]["Enabled"] is (stage==3)
        sc=code[f"OnScene{scene:05d}"]
        assert sc[imgPC][3]=="ScreenImage" and tab[sc[imgPC+1][3]]==screen
        assert sc[openPC][3]=="LogMessageContentOpen" and tab[sc[openPC+1][3]]==content
        for k,end in zip(GATES,(328,298)):
            pc=152 if stage==3 else (254 if k=="IsAcceptEvent" else 230)
            assert code[k][pc-3][3]==f"SEQ_{stage}"
            assert code[k][pc:pc+6]==c.callbacks.plain("BASE_ID_PLAYER",True,pc+6,end)
        role,=[r for r in roles if r["cfc"]==cfc]
        assert role["binding"]==[A,stage,content,instance]
        ids=[r["text"] for r in role["objectives"]]
        assert ids==([20400,20401,20402,20403,20404,20414] if stage==3 else [])
        assert role["candidate"]==([8262,10190] if stage==3 else None)
        result.append(dict(entry=entry,range=rangeId,screen=screen,openScene=scene,resultPC=pairs[stage]["pc"],
                           objectiveIds=ids,candidate=role["candidate"],r10Enabled=fields["DutyOptions"]["Enabled"],
                           following=4 if stage==3 else 255))
    return result


def arrival(t,ref,tab,fs,code):
    a,b=(code[k] for k in GATES)
    assert tab["TERRITORYTYPE0"]==880
    assert a[212:235]==[
        ("GETTABLE",7,0,"SEQ_4"),("EQ",0,6,7),("JMP",0,251,0),
        ("GETTABLE",7,0,"BASE_ID_TERRITORY_TYPE"),("EQ",0,3,7),("JMP",0,239,0),
        ("GETTABLE",7,0,"OBJ_KIND_PC"),("EQ",0,2,7),("JMP",0,236,0),
        ("SELF",7,0,"GetCurrentTerritoryType"),("CALL",7,2,2),("GETTABLE",8,0,"TERRITORYTYPE0"),
        ("EQ",0,7,8),("JMP",0,328,0),("SELF",8,1,"GetQuestBitFlag8"),("MOVE",10,5,0),
        ("LOADK",11,1,0),("CALL",8,4,2),("EQ",1,8,False),("JMP",0,233,0),
        ("LOADBOOL",8,0,1),("LOADBOOL",8,1,0),("RETURN",8,2,0)]
    assert b[215:221]==c.callbacks.plain("BASE_ID_TERRITORY_TYPE",True,221,298)
    cut=code["OnScene00026"]
    assert cut[22][3]=="PlayCutScene" and tab[cut[23][3]]==2050
    assert tab["ACTOR10"]==1030320 and fs["IsAcceptEvent"].consts[260-256]==1
    for stage,slot in [(4,25),(5,27),(255,36)]:
        assert c.listener(t,ref,stage,1030320)["slot"]==slot
    for pc in (239,260):
        assert c.old.selector(a,pc,3)==("ACTOR10",328)
        assert a[pc+3][3]=="GetQuestUI8AL" and a[pc+6]==("LT",1,7,260)
    assert a[323:328]==c.callbacks.plain("ACTOR10",True,328,328)[:5]
    for pc in (221,236,293):
        length=min(6,298-pc)
        assert b[pc:pc+length]==c.callbacks.plain("ACTOR10",False,298,298)[:length]
    for i in (28,29,39):
        ask=code[f"OnScene{i:05d}"]
        assert ask[17][3]=="YesNo" and ask[20][3]=="DEFAULT_NO"
        assert ask[21:23]==[("CALL",3,6,2),("RETURN",3,2,0)]
    return dict(stage=4,area=880,range=9941946,slot=24,flagClear=1,acceptPC=215,
                sceneHint=26,movie=2050,r10Step=False,
                guard=dict(npc=1030320,area=814,level=7936242,slots=[25,27,36],menuHints=[28,29,39],required="OPEN"))


def report(t,d,ref,tab,raw,fs,code,seqs):
    assert t["TargetEnd"]==1030303 and c.listener(t,ref,255,1030303)["slot"]==28
    assert t["TodoParams[5].ToDoLocation[0]"]==7955854
    assert d["steps"][-1]["type"]=="report" and links.targets(d["steps"][-1])==[1030303]
    assert tab["ACTOR11"]==1030303
    ends={k:rc.endpoint(fs[k],seqs,tab,"ACTOR11") for k in GATES}
    assert all(v["stagePC"] is not None and v["needsZero"] for v in ends.values())
    _,paid=rc.script(raw)
    assert [paid[k] for k in ("scene","rewardPC","completePC")]==[30,75,81]
    assert d["rewards"]["gil"]==t["GilReward"]==7632 and not d["rewards"]["items"] and not d["rewards"]["optionalItems"]
    assert t["OtherReward"]==2 and not d["rewards"]["systemRewards"]
    current,=[v for v in read(H/"duty-aether/verified.json")["rows"] if v["quest"]==A]
    assert [current[k] for k in ("receiverArea","current","zone","group","slot","required")]==[880,2818233,814,16,0,9]
    assert u.native("AetherCurrent",{2818233})[2818233]["Column0"]==A
    a=code["OnScene00031"]
    assert tab["QUEST_01"]==66031 and a[:7]==[
        ("LOADK",4,0,0),("SELF",5,1,"IsQuestCompleted"),("GETTABLE",7,0,"QUEST_01"),("CALL",5,3,2),
        ("TEST",5,0,0),("JMP",0,7,0),("LOADK",4,1,0)]
    assert [(i,tab[a[i+1][3]]) for i,v in enumerate(a) if v[3]=="PlayCutScene"]==[(11,2051),(20,2052),(29,2053),(40,2054)]
    assert a[32:34]==[("MOVE",9,4,0),("CALL",5,5,1)]
    assert all(v[3]!="QUEST_01" for v in code["OnScene00030"])
    return dict(receiver=1030303,slot=28,level=7955854,area=880,conditions=ends,reward=paid,gil=7632,items=[],
                questCurrent=dict(id=2818233,zone=814,group=16,required=9),
                scene31=dict(movies=[2051,2052,2053,2054],parameterQuest=66031,passedTo=2053,orderVsReward="OPEN"))


if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    result=extract()
    (HERE/"verified.json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    q=result["quests"][A]
    print(list(result["quests"]),[r["entry"]["cfc"] for r in q["duties"]],q["arrival"]["range"],
          q["report"]["questCurrent"],result["dispatch"])
