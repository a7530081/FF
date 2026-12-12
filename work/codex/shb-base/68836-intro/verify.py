"""68836 and 68837 static evidence only. Do not dispatch scenes or execute game bytecode."""
import gzip
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import struct
import math
import sys

HERE=Path(__file__).resolve().parent
H=HERE.parents[1]/"expansion-handoff"
sys.dont_write_bytecode=True
A,B=68836,68837


def module(name,p):
    spec=importlib.util.spec_from_file_location(name,p)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


old=module("board",H.parent/"sb-base/68005-intro/verify.py")
local=module("layout",HERE.parents[1]/"hw-base/multi-talk-placements/collect.py")
c,u,links,rc,post,read,ARCH=old.c,old.u,old.links,old.rc,old.post,old.read,old.ARCH

OBJECTS={
    844:{7919070:(8,1028923,242727,576)},
    813:{7919040:(8,1028928,242724,69616),7928725:(8,1028930,242724,69704),
         7929693:(8,1029846,242724,70320),7929694:(8,1029847,242724,70408),
         7929695:(8,1029848,242724,70496),7929696:(8,1029849,242724,70584),
         7929698:(45,2009808,242724,70672),7936843:(45,2010024,244084,47284),
         7936847:(45,2010028,244084,47488)}}


def layout(levels):
    out={}
    num=local.u32
    for area,t in c.terms.rows("TerritoryType",["Bg"],set(OBJECTS)).items():
        base="bg/"+t["Bg"]
        lvb,_=local.archives.read(base+".lvb")
        header=20+num(lvb,32)
        first=header+num(lvb,header)
        sets={num(lvb,first+28*i+4):num(lvb,first+28*i+16) for i in range(num(lvb,header+4))}
        link={844:[237408,254682],813:[154372]}[area]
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
    levels=u.native("Level",{7934299,7929697,7929699,7919066}|{k for d in OBJECTS.values() for k in d},
                    {"Type","Object","Territory","X","Y","Z"})
    quests={}
    for q,prev,start,base,accepted in [(A,[68826,68835],7919070,1028923,27),(B,[A],7929693,1029846,1390)]:
        t,d=tc[q],defs[q]
        line,ref=refs[q]
        assert not d["enabled"] and t["ClassJobCategory0"]==d["requirements"]["categoryId"]==142
        assert t["Expansion"]==3 and t["ClassJobLevel[0]"]==d["level"]==71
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
        off=0 if q==A else 3
        assert code["OnScene00000"][off:off+11]==[
            ("SELF",3,0,"QuestOffer"),("MOVE",5,2,0),("MOVE",6,1,0),("CALL",3,4,2),
            ("TEST",3,0,0),("JMP",0,off+9,0),("LOADK",3,1,0),("RETURN",3,2,0),("JMP",0,off+11,0),
            ("LOADK",3,0,0),("RETURN",3,2,0)]
        assert code["OnScene00001"][accepted][3]=="QuestAccepted"
        scene=4 if q==A else 1
        a=code[f"OnScene{scene:05d}"]
        assert not any(v[3] in ("CreateCharacter","Menu","YesNo","CancelEventScene") for v in a)
        bindings=[]
        levelsToBind=[7929694,7929695,7929696]+([] if q==A else [7928725])
        calls=[j for j,v in enumerate(a) if v[3]=="BindCharacter"]
        for i,(key,j) in enumerate(zip(levelsToBind,calls,strict=True)):
            position=levels[key]
            assert j==6+3*i and tab[a[j+1][3]]==key and a[j+1][3]==f"BIND_ACTOR{i+1}"
            assert position["Territory"]==813 and position["Type"]==8
            npc=position["Object"]
            slot=c.listener(t,ref,3 if q==A else 0,npc)["slot"]
            assert slot==i+(3 if q==A else 0)
            bindings.append(dict(npc=npc,level=key,slot=slot,pc=j))
        info=quests[q]=dict(issuer=base,level=start,area=levels[start]["Territory"],slot=None,
                            previous=prev,raw=src["raw"],sha256=src["sha256"],r10Line=line,
                            offerPC=off,acceptedPC=accepted,bindingScene=scene,bindings=bindings)
        if q==B:
            info["conditions"]={k:post.branch(fs[k],0,"ACTOR0",seqs,tab) for k in ("IsAcceptEvent","IsAnnounce")}
            assert c.listener(t,ref,1,1028929)["slot"]==9
            assert levels[7919066]["Object"]==1028929 and levels[7919066]["Territory"]==819
            assert links.targets(d["steps"][1])==[1028929]
            info["following"]=dict(level=7919066,slot=9,area=819,npc=1028929)
            continue
        assert code["OnScene00001"][2][3]=="PlayCutScene" and tab[code["OnScene00001"][3][3]]==1975
        info["movie"]=1975
        info["contacts"]=contacts(t,d,fs,code,tab,seqs,ref)
        info["duty"]=duty(t,d,fs,code,tab,seqs,ref,levels,raw)
        info["currents"]=currents(t,ref,levels)
    names={r[0]:r[1] for r in read(ARCH/"tables/ENpcResident.json")["rows"]}
    assert {names[n] for n in (1028923,1028928,1029846)}=={"水晶公"}
    return dict(quests=quests,layout=layout(levels),dispatch="OPEN",live=False,enabled=False)


def contacts(t,d,fs,code,tab,seqs,ref):
    for key in ("IsAcceptEvent","IsAnnounce"):
        a=code[key]
        assert not {"SEQ_0","SEQ_1","SEQ_2"}.intersection(fs[key].consts)
        pos=5
        labels=[]
        while pair:=c.old.selector(a,pos,6):
            name,pos=pair
            labels.append(name)
        assert labels==["SEQ_3","SEQ_4","SEQ_5","SEQ_FINISH"]
        assert a[pos:]==c.old.FALSE_END
    # UI/display and gimmick functions are not the dispatch callbacks.
    for key in ("IsTodoChecked","GetTodoArgs"):
        assert code[key][5][3]=="SEQ_0"
    gimmick=code["GetGimmickState"]
    assert [gimmick[i][3] for i in (9,13,32)]==["SEQ_1","SEQ_2","IsBattleNpcTriggerOwner"]
    assert gimmick[12]==gimmick[16]==("JMP",0,32,0)
    assert fs["IsTodoChecked"].consts[261-256]==1
    out=[]
    for stage,npc,area,lid in [(1,1028923,844,7919070),(2,1028928,813,7919040),(3,1029846,813,7929693)]:
        i=stage-1
        assert tab[f"ACTOR{i}"]==npc and t[f"TodoParams[{i}].ToDoLocation[0]"]==lid
        assert d["steps"][stage]["type"]=="talk" and links.targets(d["steps"][stage])==[npc]
        assert any(v["sequence"]==stage and v["interaction"]=="Interact" and
                   v["remaining_consumers"][0]["actor_id"]==npc for v in ref["steps"])
        listener=c.listener(t,ref,stage,npc)
        assert listener["slot"]==i and listener["condition"]==(stage==3)
        assert t[f"QuestListenerParams[{i}].VisibleBool"]==(stage==3)
        j=10+i*11
        assert code["IsTodoChecked"][j]==("EQ",0,2,i) and code["IsTodoChecked"][j+2][3]=="GetQuestUI8AL"
        assert code["IsTodoChecked"][j+5]==("LE",1,261,5)
        gates=None
        if stage==3:
            gates={k:post.branch(fs[k],3,"ACTOR2",seqs,tab) for k in ("IsAcceptEvent","IsAnnounce")}
        else:
            a=code[f"OnScene{stage+1:05d}"]
            assert [a[j][3] for j in (12,18,39,47)]==["Talk","Talk","WalkOut","Transparency"]
            assert [a[j][3].split("_")[-1] for j in (15,21)]==(["000","001"] if stage==1 else ["010","011"])
            assert "MYSTERYVOICE" in a[15][3] and "MYSTERYVOICE" in a[21][3]
        out.append(dict(stage=stage,npc=npc,level=lid,area=area,slot=i,sceneHint=stage+1,conditions=gates,
                        visibleColumn=(stage==3),dispatch="OPEN"))
    return out


def duty(t,d,fs,code,tab,seqs,ref,levels,raw):
    sc=code["OnScene00004"]
    assert sc[758][3]=="ScreenImage" and tab[sc[759][3]]==742
    assert sc[766][3]=="LogMessageContentOpen" and tab[sc[767][3]]==72
    hint,=[v for v in ref["steps"] if v["sequence"]==4 and v["interaction"]=="Duty"]
    fields=hint["remaining_consumers"][0]["known_step_fields"]
    assert fields["DutyOptions"]["ContentFinderConditionId"]==676 and fields["TerritoryId"]==813
    assert not any(v["sequence"]==5 for v in ref["steps"])
    _,pairs=c.director(raw,tab,seqs)
    assert pairs=={4:dict(pc=6,constant="INSTANCEDUNGEON0",content=72)}
    for stage,lid,area,event,slot in [(4,7934299,837,5010000,6),(5,7929697,813,5020000,11)]:
        assert [levels[lid][k] for k in ("Type","Object","Territory")]==[51,0,area]
        assert d["steps"][stage]["type"]=="unresolved" and d["steps"][stage]["areaRows"][0]["rows"]==[lid]
        assert t[f"TodoParams[{stage-1}].ToDoLocation[0]"]==lid and c.listener(t,ref,stage,event)["slot"]==slot
    assert c.listener(t,ref,4,1029846)["slot"]==7
    entry,=[v for v in read(H/"duty-dawn-bindings/verified.json")["chains"] if v["quest"]==A]
    assert entry["located"] and [entry[k] for k in ("stage","cfc","content","slot","instanceZone","eobj",
        "handler","level","zone","arraySlot","guide")]==[4,676,72,6,837,2009808,853991,7929698,813,0,1900745]
    assert u.native("EObj",{2009808})[2009808]["Column9"]==entry["handler"]
    a=code["IsAcceptEvent"]
    assert tab["TERRITORYTYPE0"]==813
    assert a[80:103]==[
        ("GETTABLE",7,0,"SEQ_5"),("EQ",0,6,7),("JMP",0,107,0),
        ("GETTABLE",7,0,"BASE_ID_TERRITORY_TYPE"),("EQ",0,3,7),("JMP",0,169,0),
        ("GETTABLE",7,0,"OBJ_KIND_PC"),("EQ",0,2,7),("JMP",0,104,0),
        ("SELF",7,0,"GetCurrentTerritoryType"),("CALL",7,2,2),("GETTABLE",8,0,"TERRITORYTYPE0"),
        ("EQ",0,7,8),("JMP",0,169,0),("SELF",8,1,"GetQuestBitFlag8"),("MOVE",10,5,0),
        ("LOADK",11,1,0),("CALL",8,4,2),("EQ",1,8,False),("JMP",0,101,0),
        ("LOADBOOL",8,0,1),("LOADBOOL",8,1,0),("RETURN",8,2,0)]
    assert code["IsAnnounce"][83:89]==c.callbacks.plain("BASE_ID_TERRITORY_TYPE",True,151,151)
    cut=code["OnScene00012"]
    assert {v[0] for v in cut}<={"SELF","LOADK","GETTABLE","CALL","RETURN"}
    assert [i for i,v in enumerate(cut) if v[0]=="RETURN"]==[42]
    assert [(i,tab[cut[i+1][3]]) for i,v in enumerate(cut) if v[3]=="PlayCutScene"]==[(13,1976),(22,1977),(31,1978)]
    assert [i for i,v in enumerate(cut) if v[3]=="ResetSkip"]==[16,25,34]
    assert [cut[i][3] for i in (9,40)]==["BeginCutScene","EndCutScene"]
    for i in (8,9,10):
        menu=code[f"OnScene{i:05d}"]
        assert menu[0][3]=="Menu" and menu[5]==("CALL",3,6,2)
    assert t["TargetEnd"]==1029846 and c.listener(t,ref,255,1029846)["slot"]==12
    assert t["TodoParams[5].ToDoLocation[0]"]==7929693
    assert d["steps"][-1]["type"]=="report" and links.targets(d["steps"][-1])==[1029846]
    ends={k:rc.endpoint(fs[k],seqs,tab,"ACTOR2") for k in ("IsAcceptEvent","IsAnnounce")}
    assert all(v["stagePC"] is not None and not v["needsZero"] for v in ends.values())
    _,paid=rc.script(raw)
    assert [paid[k] for k in ("scene","rewardPC","completePC")]==[13,33,39]
    assert d["rewards"]["gil"]==t["GilReward"]==4663 and not d["rewards"]["items"] and not d["rewards"]["optionalItems"]
    obj,=[r for r in read(H/"duty-objective-roles/verified.json")["rows"] if r["cfc"]==676]
    ids=[r["text"] for r in obj["objectives"]]
    assert obj["binding"]==[A,4,72,837] and ids==list(range(22100,22106)) and obj["candidate"]==[8301,10124]
    return dict(openScene=4,screen=742,entry=entry,instanceRange=7934299,resultPC=6,
                objectiveIds=ids,candidate=obj["candidate"],menuHints=[8,9,10],
                arrival=dict(slot=11,stage=5,territory=813,level=7929697,bit=1,pc=83),
                cut=dict(scene=12,order=[1976,1977,1978],branches=False,skip="OPEN"),
                report=dict(level=7929693,npc=1029846,area=813,slot=12,finish=ends,reward=paid,gil=4663))


def currents(t,ref,levels):
    checks=[]
    for stage,lid,base,current in [(2,7936843,2010024,2818223),(3,7936847,2010028,2818227)]:
        hint,=[r["remaining_consumers"][0]["known_step_fields"] for r in ref["steps"]
               if r["sequence"]==stage and r["interaction"]=="AttuneAetherCurrent"]
        assert [hint[x] for x in ("TerritoryId","AetherCurrentId","DataId")]==[813,current,base]
        assert u.native("EObj",{base})[base]["Column9"]==current
        assert u.native("AetherCurrent",{current})[current]["Column0"]==0
        dist=math.dist([levels[lid][k] for k in "XYZ"],[hint["Position"][k] for k in "XYZ"])
        assert dist<0.05 and all(t[f"QuestListenerParams[{j}].Listener"]!=base for j in range(64))
        checks.append(dict(stage=stage,level=lid,base=base,current=current,distance=round(dist,5),required="OPEN"))
    return checks


if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    result=extract()
    (HERE/"verified.json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    print(list(result["quests"]),result["quests"][A]["previous"],result["quests"][A]["duty"]["cut"],
          result["quests"][A]["currents"],result["dispatch"])
