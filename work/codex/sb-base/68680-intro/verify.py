"""68680 and 68681 static evidence only. Do not dispatch scenes or execute game bytecode."""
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
A,B=68680,68681


def module(name,p):
    spec=importlib.util.spec_from_file_location(name,p)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


old=module("board",HERE.parent/"68005-intro/verify.py")
local=module("layout",HERE.parents[1]/"hw-base/multi-talk-placements/collect.py")
c,u,links,rc,post,read,ARCH=old.c,old.u,old.links,old.rc,old.post,old.read,old.ARCH

# Stage, quest slot, scene, Level, actor, area. The Level key is not the actor ID.
BIND={
    A:[(0,0,1,7343652,1025545,744),(0,1,1,7592104,1026259,744),(0,2,1,7592105,1026260,744)],
    B:[(0,0,1,7592889,1026269,759),(0,1,1,7592895,1026270,759),
       (0,2,1,7592906,1026271,759),(0,3,1,7592908,1026272,759),
       (2,7,8,7343652,1025545,744),(2,8,8,7593139,1026273,744),
       (2,9,8,7593141,1026274,744),(2,10,8,7593143,1026275,744),(255,24,26,7593146,1026278,744)]}
OBJECTS={
    614:{7592853:(8,1026261,150826,69840),7603507:(45,2009596,150826,70456)},
    744:{7226899:(45,2009289,139700,148),7350474:(8,1025597,141345,3568)},
    759:{7226675:(8,1024974,139677,33880),7295572:(8,1025354,139686,35196),
         7592887:(8,1026268,150827,37076),7593096:(8,1026276,150828,37908)}}


def layout(levels):
    out={}
    num=local.u32
    for area,t in c.terms.rows("TerritoryType",["Bg"],set(OBJECTS)).items():
        base="bg/"+t["Bg"]
        lvb,_=local.archives.read(base+".lvb")
        header=20+num(lvb,32)
        first=header+num(lvb,header)
        sets={num(lvb,first+28*i+4):num(lvb,first+28*i+16) for i in range(num(lvb,header+4))}
        link={614:127112,744:138115,759:138739}[area]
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
    places={7604054,7592969,7603486,7226900,7593274,7592935}
    places.update(k for group in OBJECTS.values() for k in group)
    places.update(v[3] for group in BIND.values() for v in group)
    levels=u.native("Level",places,{"Object","Type","Territory","X","Y","Z"})
    def check(lid,obj,zone,kind=8):
        v=levels[lid]
        assert (v["Object"],v["Territory"],v["Type"])==(obj,zone,kind)
    tabs={}
    ops={}
    scripts={}
    out={}
    for q,prev,issuer,start,area,end,loc,final,slot,actor,gil,pc,reward in [
        (A,68679,1025597,7350474,744,1026268,7592887,759,20,"ACTOR13",4265,176,21),
        (B,A,1026268,7592887,759,1025597,7350474,744,19,"ACTOR6",1007,141,22)]:
        t,d=tc[q],defs[q]
        assert not d["enabled"] and t["Expansion"]==2 and t["ClassJobLevel[0]"]==d["level"]==70
        assert not d["rewards"]["optionalItems"]
        assert t["ClassJobCategory0"]==d["requirements"]["categoryId"]==142 and t["PreviousQuestJoin"]==1
        assert [t[f"PreviousQuest[{i}]"] for i in range(3)]==[prev,0,0] and d["requirements"]["previous"]==[prev]
        assert (t["IssuerStart"],t["IssuerLocation"],t["TargetEnd"])==(issuer,start,end)
        assert d["rewards"]["gil"]==t["GilReward"]==gil and not d["rewards"]["items"] and t["OtherReward"]==0
        assert links.targets(d["steps"][0])==[issuer] and links.targets(d["steps"][-1])==[end]
        check(start,issuer,area)
        check(loc,end,final)
        assert not any(t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==0 and
                       t[f"QuestListenerParams[{i}].Listener"]==issuer for i in range(64))
        line,ref=refs[q]
        assert not ref["official_server_progression_verified"] and c.listener(t,ref,255,end)["slot"]==slot
        for s,action,npc in [(0,"AcceptQuest",issuer),(255,"CompleteQuest",end)]:
            assert any(r["sequence"]==s and r["interaction"]==action and
                       any(v.get("actor_id")==npc for v in r["remaining_consumers"]) for r in ref["steps"])
        src=meta[str(q)]
        path=(ARCH/src["raw"]).resolve()
        assert (ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
        raw=path.read_bytes()
        assert sha256(raw).hexdigest()==src["sha256"] in ref["callback_source_hashes"]
        fs=scripts[q]=old.registered(raw)
        code=ops[q]={k:u.instructions(f) for k,f in fs.items()}
        tab=tabs[q]=u.params(t,"QuestParams",50,"ScriptArg")
        assert tab["ACTOR0"]==issuer and tab[actor]==end and "SEQ_0" not in tab
        assert not any("CancelEventScene" in f.consts for f in fs.values())
        assert code["OnScene00000"][3:14]==[
            ("SELF",3,0,"QuestOffer"),("MOVE",5,2,0),("MOVE",6,1,0),("CALL",3,4,2),
            ("TEST",3,0,0),("JMP",0,12,0),("LOADK",3,1,0),("RETURN",3,2,0),("JMP",0,14,0),
            ("LOADK",3,0,0),("RETURN",3,2,0)]
        assert code["OnScene00001"][pc][3]=="QuestAccepted"
        ends={k:rc.endpoint(fs[k],seqs,tab,actor) for k in ("IsAcceptEvent","IsAnnounce")}
        assert all(r["stagePC"] is not None and r["needsZero"] for r in ends.values())
        _,paid=rc.script(raw)
        assert paid["scene"]==reward
        route=[]
        steps={x["seq"]:x for x in d["steps"]}
        talk=[(1,"ACTOR5",1026261,7592853,614,4)] if q==A else [
            (2,"ACTOR6",1025597,7350474,744,6),(3,"ACTOR11",1026276,7593096,759,12)]
        for s,key,npc,lid,zone,index in [(0,"ACTOR0",issuer,start,area,None),*talk]:
            check(lid,npc,zone)
            assert tab[key]==npc and links.targets(steps[s])==[npc]
            if s:
                assert c.listener(t,ref,s,npc)["slot"]==index and t[f"TodoParams[{s-1}].ToDoLocation[0]"]==lid
                assert any(r["sequence"]==s and r["interaction"]=="Interact" and
                           r["remaining_consumers"][0]["actor_id"]==npc for r in ref["steps"])
            gates={k:post.branch(fs[k],s,key,seqs,tab) for k in ends}
            route.append(dict(stage=s,npc=npc,zone=zone,level=lid,slot=index,conditions=gates))
        cast=[]
        calls=sorted((int(k[7:]),j,a[j+1][3]) for k,a in code.items() if k.startswith("OnScene")
                     for j,v in enumerate(a) if v[3]=="BindCharacter")
        for i,((s,index,scene,lid,npc,zone),(num,j,key)) in enumerate(zip(BIND[q],calls,strict=True)):
            check(lid,npc,zone)
            assert num==scene and key==f"BIND_ACTOR{i}" and tab[key]==lid
            assert c.listener(t,ref,s,npc)["slot"]==index
            cast.append(dict(scene=scene,pc=j,level=lid,npc=npc,slot=index,area=zone))
        for s,j,key,movie in ([(20,6,"CUTSCENE0",1808)] if q==A else
                               [(6,2,"CUTSCENE0",1809),(22,9,"CUTSCENE1",1810)]):
            a=code[f"OnScene{s:05d}"]
            assert a[j][3]=="PlayCutScene" and a[j+1][3]==key and tab[key]==movie
        if q==A:
            _,pairs=c.director(raw,tab,seqs)
            assert pairs=={2:dict(pc=6,constant="INSTANCEDUNGEON0",content=63)}
        out[q]=dict(raw=src["raw"],sha256=src["sha256"],r10Line=line,issuer=issuer,issuerLevel=start,
                    issuerSlot=None,acceptScene=1,acceptedPC=pc,route=route,end=end,level=loc,slot=slot,
                    finish=ends,reward=paid,gil=gil,bindings=cast)
    names={r[0]:r[1] for r in read(ARCH/"tables/ENpcResident.json")["rows"]}
    assert {names[n] for n in (1026261,1026268,1025597)}=={"飛燕"}
    assert names[1024974]==names[1025354]=="歸燕館門衛"
    return dict(quests=out,layout=layout(levels),
                duty=duty(tc[A],tabs[A],ops[A],refs[A][1],defs[A],check),
                guard=guard(tc,tabs,ops,scripts,refs,defs[B],check),enabled=False,dispatch="OPEN")

def duty(t,tab,code,ref,d,check):
    rows={v["seq"]:v for v in d["steps"]}
    assert [v["sequence"] for v in ref["steps"]]==[0,1,2,255]  # R10 omits the return step.
    hint,=[v for v in ref["steps"] if v["sequence"]==2 and v["interaction"]=="Duty"]
    fields=hint["remaining_consumers"][0]["known_step_fields"]
    assert fields["DutyOptions"]["ContentFinderConditionId"]==585 and fields["TerritoryId"]==614
    for stage,lid,area,event,slot in [(2,7604054,1173,5010000,11),(3,7592969,759,5020000,19)]:
        check(lid,0,area,51)
        assert rows[stage]["type"]=="unresolved" and rows[stage]["areaRows"][0]["rows"]==[lid]
        assert t[f"TodoParams[{stage-1}].ToDoLocation[0]"]==lid and c.listener(t,ref,stage,event)["slot"]==slot
    assert c.listener(t,ref,2,1026261)["slot"]==12
    sc=code["OnScene00006"]
    assert sc[24][3]=="ScreenImage" and tab[sc[25][3]]==637
    assert sc[30][3]=="LogMessageContentOpen" and tab[sc[31][3]]==63
    entry,=[v for v in read(H/"duty-dawn-bindings/verified.json")["chains"] if v["quest"]==A]
    assert entry["located"] and [entry[k] for k in ("stage","cfc","content","slot","instanceZone","eobj",
        "handler","level","zone","arraySlot","guide")]==[2,585,63,11,1173,2009596,853848,7603507,614,0,1900730]
    assert u.native("EObj",{2009596})[2009596]["Column9"]==entry["handler"]
    assert tab["TERRITORYTYPE1"]==759 and tab["POPRANGE1"]==7592935
    check(7592935,0,759,40)
    a=code["IsAcceptEvent"]
    assert a[164:187]==[
        ("GETTABLE",7,0,"SEQ_3"),("EQ",0,6,7),("JMP",0,191,0),
        ("GETTABLE",7,0,"BASE_ID_TERRITORY_TYPE"),("EQ",0,3,7),("JMP",0,223,0),
        ("GETTABLE",7,0,"OBJ_KIND_PC"),("EQ",0,2,7),("JMP",0,188,0),
        ("SELF",7,0,"GetCurrentTerritoryType"),("CALL",7,2,2),("GETTABLE",8,0,"TERRITORYTYPE1"),
        ("EQ",0,7,8),("JMP",0,223,0),("SELF",8,1,"GetQuestBitFlag8"),("MOVE",10,5,0),
        ("LOADK",11,1,0),("CALL",8,4,2),("EQ",1,8,False),("JMP",0,185,0),
        ("LOADBOOL",8,0,1),("LOADBOOL",8,1,0),("RETURN",8,2,0)]
    assert code["IsAnnounce"][167:173]==c.callbacks.plain("BASE_ID_TERRITORY_TYPE",True,205,205)
    oldrow,=[v for v in read(H/"duty-return/verified.json")["bindings"] if v["quest"]==A]
    assert oldrow["sequence"]==2 and oldrow["pc"]==6 and oldrow["area"]["pc"]==167
    assert oldrow["area"]["territory"]==759 and oldrow["area"]["listener"]["slot"]==19
    return dict(entry=entry,openScene=6,screen=637,range=7604054,resultPC=6,
                arrival=dict(stage=3,area=759,range=7592969,slot=19,flag=1,pc=167,scene=20,movie=1808),
                missingFromR10=[3],needsZero=True)


def guard(tc,tabs,ops,scripts,refs,d,check):
    t,tab,code,ref=tc[B],tabs[B],ops[B],refs[B][1]
    steps={v["seq"]:v for v in d["steps"]}
    assert steps[1]["type"]=="unresolved" and links.targets(steps[1])==[1024974]
    assert t["TodoParams[0].ToDoLocation[0]"]==7603486 and steps[1]["areaRows"][0]["rows"]==[7603486]
    assert tabs[A]["ACTOR4"]==1025354 and c.listener(tc[A],refs[A][1],0,1025354)["slot"]==3
    assert tab["ACTOR5"]==1024974 and [c.listener(t,ref,s,1024974)["slot"] for s in [1,2,3,255]]==[5,11,18,25]
    assert c.listener(t,ref,1,5020000)["slot"]==4
    assert tab["TERRITORYTYPE0"]==tabs[A]["TERRITORYTYPE0"]==744
    check(7603486,0,744,51)
    for k,v in [("POPRANGE0",7226900),("POPRANGE1",7593274)]:
        assert tab[k]==v
        check(v,0,744,40)
    assert ops[A]["IsAcceptEvent"][47:53]==c.callbacks.plain("ACTOR4",True,223,223)
    assert ops[A]["IsAnnounce"][47:53]==c.callbacks.plain("ACTOR4",True,205,205)
    assert code["IsAcceptEvent"][56:62]==c.callbacks.plain("BASE_ID_TERRITORY_TYPE",True,62,238)
    assert code["IsAnnounce"][56:62]==c.callbacks.plain("BASE_ID_TERRITORY_TYPE",True,62,226)
    assert code["IsAnnounce"][62:68]==c.callbacks.plain("ACTOR5",False,226,226)
    assert scripts[B]["IsAcceptEvent"].consts[260-256]==1
    assert code["IsAcceptEvent"][62:74]==[
        ("GETTABLE",7,0,"ACTOR5"),("EQ",0,3,7),("JMP",0,238,0),("SELF",7,1,"GetQuestUI8AL"),
        ("MOVE",9,5,0),("CALL",7,3,2),("LT",1,7,260),("JMP",0,71,0),("LOADBOOL",7,0,1),
        ("LOADBOOL",7,1,0),("RETURN",7,2,0),("JMP",0,238,0)]
    for q,scenes in [(A,[5]),(B,[7,13,20,28])]:
        prompt=ops[q][f"OnScene{scenes[0]:05d}"][22][3]
        for scene in scenes:
            a=ops[q][f"OnScene{scene:05d}"]
            assert "KIENKANGATEKEEPER" in a[15][3] and a[21:27]==[
                ("SELF",3,0,"YesNo"),("GETTABLE",5,0,prompt),("LOADNIL",6,7,0),
                ("GETTABLE",8,0,"DEFAULT_NO"),("CALL",3,6,2),("RETURN",3,2,0)]
    for s in (1,255):
        gate,=[v["remaining_consumers"] for v in ref["steps"] if v["sequence"]==s and v["interaction"]=="Interact"]
        assert gate[0]["actor_id"]==1024974 and gate[1]["value"]==[dict(Prompt=prompt,Type="YesNo",Yes=True)]
        assert gate[2]["value"]==744
    exitrow,=[r["remaining_consumers"] for r in ref["steps"] if r["sequence"]==3 and
              r["remaining_consumers"][0].get("actor_id")==2009289]
    assert exitrow[1]["value"]==759 and u.native("EObj",{2009289})[2009289]["Column9"]==131294
    assert all(t[f"QuestListenerParams[{i}].Listener"]!=2009289 for i in range(64))
    a=code["OnScene00014"]
    assert a[36][3]=="CreateCharacter" and tab[a[37][3]]==1003125
    assert a[284][3]=="Menu" and a[288]==("CALL",5,5,2) and [a[i][3][-3:] for i in (286,287)]==["001","002"]
    assert a[292:294]==[("EQ",0,5,1),("JMP",0,307,0)] and a[306]==("JMP",0,319,0)
    return dict(before=dict(npc=1025354,level=7295572,area=759,slot=3,sceneHint=5),
                after=dict(npc=1024974,level=7226675,area=759,slots=[5,11,18,25],
                           sceneHints=[7,13,20,28],defaultNo=True,acceptBelow=1,announce=False),
                arrival=dict(range=7603486,zone=744,sceneHint=6,movie=1809,slot=4,territoryChecked=False),
                exit=dict(area=744,level=7226899,object=2009289,listener=None,destinationHint=759),
                scene14=dict(created=1003125,menuPC=284,choices=2),scene22=dict(movie=1810),
                mandatoryTravel="OPEN")


if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    result=extract()
    (HERE/"verified.json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    print(list(result["quests"]),[len(v["bindings"]) for v in result["quests"].values()],
          result["duty"]["entry"]["cfc"],result["guard"]["arrival"],result["dispatch"])
