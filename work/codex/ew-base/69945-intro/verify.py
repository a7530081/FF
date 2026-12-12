"""69945 contacts, duty, choice and 69946 offer. Static data, no service or game execution."""
import gzip
import struct
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
H=HERE.parents[1]/"expansion-handoff"
Q=69945
sys.dont_write_bytecode=True
sys.path.insert(0,str(H/"duty-post-talk"))
import collect_post as post
spec=importlib.util.spec_from_file_location("stage_links",H/"duty-stage-links/verify.py")
links=importlib.util.module_from_spec(spec)
spec.loader.exec_module(links)
c=links.c
u=c.src
read=u.read
ARCH=c.branch.ARCHIVE


def registered(raw):
    funcs={f.path:f for f in u.iter_protos(u.parse(raw))}
    reg={}
    for f in funcs.values():
        ops=u.instructions(f)
        assert not any(op[0]=="SETTABLE" and op[2]=="SEQ_0" for op in ops)
        for a,b in zip(ops,ops[1:]):
            if a[0]=="CLOSURE" and b[0]=="SETTABLE" and b[1]==0 and b[3]==a[1]:
                reg[b[2]]=funcs[f"{f.path}.{a[2]}"]
    return reg


A,B=69945,69946
spec=importlib.util.spec_from_file_location("receivers",H/"duty-receivers/verify.py")
rc=importlib.util.module_from_spec(spec)
spec.loader.exec_module(rc)


sys.path.insert(0,str(H/"duty-objective-roles"))
import collect_roles as roles


def extract():
    defs={q["questId"]:q for fp in sorted(HERE.parent.glob("*definitions*/*definitions.patch"))
          for q in links.added_json(fp)["quests"]if q["questId"]in (A,B)}
    tc=u.native("Quest",{A,B})
    seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
    assert seqs["SEQ_FINISH"]==255 and "SEQ_0" not in seqs
    meta=read(H/"objective-args/sources.json")
    with gzip.open(c.branch.ROUTES,"rt",encoding="utf8") as fd:
        refs={r["quest_id"]:(i,r)for i,s in enumerate(fd,1)if (r:=json.loads(s))["quest_id"]in tc}
    ids={8951431,8951434,8951443,8951447,8951530,8951507,9058412,8951510,8951468,
         8951474,9028442,8951501,8861124,8929654,8929915,8951483,8951519,*range(8951448,8951454),*range(8951511,8951518)}
    levels=u.native("Level",ids,{"Object","Territory","Type","X","Y","Z"})
    def check(lid,obj,zone,kind=8):
        v=levels[lid]
        assert (v["Object"],v["Territory"],v["Type"])==(obj,zone,kind)
    out,ops,tabs,bindings={},{},{},[]
    for q,prev,issuer,start,area,end,loc,zone,slot,actor,pc,accepted in [
        (A,69944,1038969,8951431,962,1038992,8951510,963,42,"ACTOR25",3,30),
        (B,A,1038992,8951510,963,1037318,8861124,963,26,"ACTOR14",3,342)]:
        d,t=defs[q],tc[q]
        assert d["name"]==t["Name"] and not d["enabled"] and t["Expansion"]==4
        assert t["ClassJobLevel[0]"]==d["level"]==85 and t["ClassJobCategory0"]==d["requirements"]["categoryId"]==142
        assert t["PreviousQuestJoin"]==1 and [t[f"PreviousQuest[{i}]"]for i in range(3)]==[prev,0,0]
        assert d["requirements"]["previous"]==[prev] and (t["IssuerStart"],t["IssuerLocation"],t["TargetEnd"])==(issuer,start,end)
        assert links.targets(d["steps"][0])==[issuer] and links.targets(d["steps"][-1])[0]==end
        check(start,issuer,area)
        check(loc,end,zone)
        assert not any(t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==0 and
                       t[f"QuestListenerParams[{i}].Listener"]==issuer for i in range(64))
        line,ref=refs[q]
        assert not ref["official_server_progression_verified"] and c.listener(t,ref,255,end)["slot"]==slot
        assert any(r["sequence"]==255 and r["interaction"]=="CompleteQuest" and
                   r["remaining_consumers"][0]["actor_id"]==end for r in ref["steps"])
        src=meta[str(q)]
        path=(ARCH/src["raw"]).resolve()
        assert (ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
        raw=path.read_bytes()
        assert sha256(raw).hexdigest()==src["sha256"] in ref["callback_source_hashes"]
        fs=registered(raw)
        code=ops[q]={k:u.instructions(f)for k,f in fs.items()}
        tab=tabs[q]=u.params(t,"QuestParams",50,"ScriptArg")
        assert tab["ACTOR0"]==issuer and tab[actor]==end and "SEQ_0" not in tab
        assert code["OnScene00000"][pc:pc+11]==[
            ("SELF",3,0,"QuestOffer"),("MOVE",5,2,0),("MOVE",6,1,0),("CALL",3,4,2),
            ("TEST",3,0,0),("JMP",0,pc+9,0),("LOADK",3,1,0),("RETURN",3,2,0),("JMP",0,pc+11,0),
            ("LOADK",3,0,0),("RETURN",3,2,0)]
        assert code["OnScene00001"][accepted][3]=="QuestAccepted"
        route=[]
        steps={v["seq"]:v for v in d["steps"]}
        visits=[(0,"ACTOR0",issuer,start,area,None,1)]
        if q==A:
            assert [s["type"]for s in d["steps"]]==["accept","unresolved","unresolved","talk","unresolved","unresolved","report"]
            assert all("SEQ_0"not in fs[k].consts for k in ("IsAcceptEvent","IsAnnounce"))
            assert all(not t[f"QuestListenerParams[{i}].Listener"] or t[f"QuestListenerParams[{i}].ActorSpawnSeq"]!=0 for i in range(64))
            plans=[(f.path,i,v[2],v[3])for f in u.iter_protos(u.parse(raw)) for i,v in enumerate(u.instructions(f))
                   if v[0]=="SETTABLE" and v[1]==0 and str(v[2]).startswith("PLANDEF_")]
            assert [(k,n) for k,n,_,_ in plans]==[("0.2",n)for n in range(1,22,2)]
            assert not any(key in tab for _,_,key,_ in plans)
            tab.update({k:v for _,_,k,v in plans})
            visits.append((3,"ACTOR9",1038978,8951447,957,11,13))
            _,pairs=c.director(raw,tab,seqs)
            assert pairs=={4:dict(pc=6,constant="INSTANCEDUNGEON0",content=83)}
            assert not any(r["sequence"]==5 for r in ref["steps"])
            ends={k:rc.endpoint(fs[k],seqs,tab,actor)for k in ("IsAcceptEvent","IsAnnounce")}
            assert all(v["stagePC"] is not None and not v["needsZero"] for v in ends.values())
            _,paid=rc.script(raw)
            assert [paid[k]for k in ("scene","rewardPC","completePC","skipPC")]==[43,71,77,86]
        else:
            ends=None
            assert seqs["SEQ_OFFER"]==0
            check(8951515,1038997,963)
            assert c.listener(t,ref,1,1038997)["slot"]==7 and links.targets(steps[1])==[1038997]
            assert all("SEQ_1"not in fs[k].consts for k in ("IsAcceptEvent","IsAnnounce"))
            assert code["IsQualified"][5][3]=="SEQ_OFFER" and code["IsQualified"][9][3]=="SEQ_1"
            assert [code["IsQualified"][pc]for pc in (8,12)]==[("JMP",0,93,0)]*2
            assert code["IsQualified"][93:96]==[("LOADBOOL",9,1,0),("LOADK",10,0,0),("RETURN",9,3,0)]
        for stage,key,npc,lid,z,index,scene in visits:
            check(lid,npc,z)
            assert tab[key]==npc and links.targets(steps[stage])==[npc]
            if stage:
                assert c.listener(t,ref,stage,npc)["slot"]==index and t[f"TodoParams[{stage-1}].ToDoLocation[0]"]==lid
            assert any(r["sequence"]==stage and r["interaction"]==("Interact"if stage else "AcceptQuest") and
                       any(v.get("actor_id")==npc for v in r["remaining_consumers"])for r in ref["steps"])
            predicates=None
            if stage or q==B:
                predicates={k:post.branch(fs[k],stage,key,seqs,tab) for k in ("IsAcceptEvent","IsAnnounce")}
                assert all(r["pc"]is not None for r in predicates.values())
            route.append(dict(stage=stage,base=npc,level=lid,zone=z,slot=index,sceneHint=scene,callbacks=predicates))
        out[q]=dict(name=d["name"],previous=prev,raw=src["raw"],sha256=src["sha256"],r10Line=line,category=142,level=85,
                    offerPC=pc,acceptedPC=accepted,route=route,receiver=end,receiverLevel=loc,slot=slot,finish=ends)
    base=u.native("ENpcBase",{1038969,1038992})
    assert base[1038969]["Column2"]==A and [base[1038992][f"Column{i}"]for i in (2,3)]==[A,B]
    for q,stage,n,npcs,slots,created in [
        (A,0,1,[],[],[]),(A,1,2,[],[],[1036118,1036118,1036119,1026569,1026571,1032779,1036120,1015833,1035457]),
        (A,2,4,[],[],[]),(A,3,13,list(range(1038979,1038985)),list(range(12,18)),[1036118]),
        (A,255,43,[1039000],[50],[]),(B,0,1,list(range(1038993,1039000)),list(range(7)),[])]:
        body=ops[q][f"OnScene{n:05}"]
        bind=[i for i,o in enumerate(body)if o[0]=="SELF" and o[3]=="BindCharacter"]
        make=[i for i,o in enumerate(body)if o[0]=="SELF" and o[3]=="CreateCharacter"]
        assert [tabs[q][body[i+1][3]]for i in make]==created
        group=[]
        t=tc[q]
        for i,npc,slot in zip(bind,npcs,slots,strict=True):
            lid=tabs[q][body[i+1][3]]
            z=957 if n==13 else 963
            check(lid,npc,z)
            assert c.listener(t,refs[q][1],stage,npc)["slot"]==slot
            group.append(dict(pc=i,npc=npc,level=lid,zone=z,slot=slot))
        bindings.append(dict(quest=q,stage=stage,scene=n,bound=group,created=created,createPC=make))
    return dict(quests=out,bindings=bindings,enabled=False,seqZero="OPEN",dispatch="OPEN",plans=plans,
                hall=hall(tc[A],refs[A][1],levels,check),areas=areas(tc[A],tabs[A],ops[A],refs[A][1],check),
                duty=duty(tc[A],tabs[A],ops[A],refs[A][1],check),reward=choices(tc[A],defs[A],paid),
                movies=movies(tabs[A],ops[A]),following=dict(stage=1,base=1038997,level=8951515,slot=7,dispatch="OPEN"))


def hall(t,ref,levels,check):
    # No quest object listener. Confirm the independent warp and destination in the original layouts.
    hint,=[r for r in ref["steps"]if r["sequence"]==1]
    assert hint["remaining_consumers"][0]["actor_id"]==2011936 and hint["remaining_consumers"][1]["value"]==987
    assert not any(t[f"QuestListenerParams[{i}].Listener"]==2011936 for i in range(64))
    assert [lid for lid,(z,k,obj)in rc.scan("Level",[9,5,6])if obj==2011936]==[8929654]
    check(8929654,2011936,962,45)
    assert 8929915 not in levels
    assert u.native("EObj",{2011936})[2011936]["Column9"]==854378
    options=u.native("ArrayEventHandler",{854378})[854378]
    assert [options[f"Column{j}"]for j in (0,1)]==[1704131,131403]
    warp=u.native("Warp",{131403})[131403]
    assert [warp[f"Column{j}"]for j in (0,1,11)]==[8929915,987,"要進入正廳嗎？"]
    spec=importlib.util.spec_from_file_location("intro",H/"contact-duty-intro/verify.py")
    intro=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(intro)
    local=intro.local
    u32=local.u32
    placements=[]
    for z,row in c.terms.rows("TerritoryType",["Bg"],{962,987}).items():
        path="bg/"+row["Bg"]
        lvb,_=local.archives.read(path+".lvb")
        table=20+u32(lvb,40)
        key=path.rsplit("/",1)[0]+"/planevent.lgb"
        assert key in [local.cstr(lvb,table+u32(lvb,table+4*i))for i in range(u32(lvb,44))]
        data,_=local.archives.read(key)
        lid,kind=(8929654,45)if z==962 else (8929915,40)
        (at,layer),=[(v["at"],u32(data,g["at"]))for h in local.parse(data,objects=True)["groups"]
                   for g in h["layers"]for v in g.get("objects",[])if v["id"]==lid]
        assert u32(data,at)==kind
        pos=struct.unpack_from("<3f",data,at+12)
        if z==962:
            assert u32(data,at+48)==2011936
            assert max(abs(levels[lid][k]-p)for k,p in zip("XYZ",pos))<.002
        placements.append(dict(zone=z,instance=lid,type=kind,layer=layer,offset=at,path=key,
                               sha256=sha256(data).hexdigest(),position=[round(p,5)for p in pos]))
    return dict(placements=sorted(placements,key=lambda r:r["zone"]),source=2011936,handler=854378,arraySlot=1,
                warp=131403,destination=8929915,zone=987,mandatory="OPEN",dispatch="OPEN")


def areas(t,tab,code,ref,check):
    a,b=code["IsAcceptEvent"],code["IsAnnounce"]
    out=[]
    for n,(s,p,j,slot,z,lid)in enumerate([(1,8,8,0,987,8951434),(2,41,23,2,957,8951443),(5,311,275,40,963,8951507)]):
        assert c.listener(t,ref,s,5020000)["slot"]==slot and t[f"QuestListenerParams[{slot}].QuestUInt8A"]==15
        assert t[f"TodoParams[{s-1}].ToDoLocation[0]"]==lid and tab[f"TERRITORYTYPE{n}"]==z
        check(lid,0,z,51)
        check(tab[f"POPRANGE{n}"],0,z,40)
        assert a[p-3][3]==b[j-3][3]==f"SEQ_{s}" and b[j:j+6]==c.callbacks.plain("BASE_ID_TERRITORY_TYPE",True,j+6,344)
        assert a[p:p+24]==[
            ("GETTABLE",7,0,"BASE_ID_TERRITORY_TYPE"),("EQ",0,3,7),("JMP",0,p+24,0),
            ("GETTABLE",7,0,"OBJ_KIND_PC"),("EQ",0,2,7),("JMP",0,p+21,0),
            ("SELF",7,0,"GetCurrentTerritoryType"),("CALL",7,2,2),("GETTABLE",8,0,f"TERRITORYTYPE{n}"),
            ("EQ",0,7,8),("JMP",0,403,0),("SELF",8,1,"GetQuestBitFlag8"),("MOVE",10,5,0),
            ("LOADK",11,1,0),("CALL",8,4,2),("EQ",1,8,False),("JMP",0,p+18,0),
            ("LOADBOOL",8,0,1),("LOADBOOL",8,1,0),("RETURN",8,2,0),("JMP",0,403,0),
            ("LOADBOOL",7,1,0),("RETURN",7,2,0),("JMP",0,403,0)]
        out.append(dict(stage=s,slot=slot,source=5020000,zone=z,pc=p,announcePC=j,bit=1,
                        nonPlayerPC=p+21,todo=lid,popRange=tab[f"POPRANGE{n}"]))
    assert tab["PLANDEF_LOC_POS_ACTOR0"]==8951483
    check(8951483,0,987,5)
    a2=code["OnScene00002"]
    assert a2[74][3]=="LoadMovePosition" and a2[80][3]=="Position"
    assert all(a2[i][3]=="PLANDEF_LOC_POS_ACTOR0" for i in (75,81,92,99,113,130,147,164,181,198,215))
    walk,=[r["remaining_consumers"][0]["known_step_fields"]for r in ref["steps"] if r["sequence"]==2]
    assert walk["TerritoryId"]==957 and walk["Position"]==dict(X=0,Y=0,Z=0)
    assert code["OnScene00004"][7][3]=="ContinueEventBGMUntilWarp"
    assert not any(r["sequence"]==5 for r in ref["steps"])
    assert c.listener(t,ref,5,1039684)["slot"]==41 and t["TodoParams[4].ToDoLocation[1]"]==9058412
    check(9058412,1039684,957)
    assert a[335][3]=="ACTOR24" and tab["ACTOR24"]==1039684 and a[338][3]=="GetQuestUI8AL"
    assert a[341]==("LT",1,7,264)
    v=code["OnScene00042"]
    assert [v[i][3]for i in (0,5)]==["YesNo","FadeOut"] and "HANNISHROYALGUARD"in v[1][3]
    assert v[3:5]==[("EQ",0,3,True),("JMP",0,16,0)]and v[16]==("RETURN",3,2,0)
    return dict(arrivals=out,hallScene=2,hallPosition=8951483,secondScene=4,
                guard=dict(scene=42,stage=5,zone=957,base=1039684,level=9058412,slot=41,
                           yesNoPC=0,fadePC=5,returnPC=16,transfer="OPEN"))


def duty(t,tab,code,ref,check):
    check(8951468,2012228,957,45)
    check(8951530,0,970,51)
    assert c.listener(t,ref,4,5010000)["slot"]==25 and c.listener(t,ref,4,1038978)["slot"]==26
    assert [t[f"TodoParams[{i}].ToDoLocation[0]"]for i in range(6)]==[8951434,8951443,8951447,8951530,8951507,8951510]
    previous,=[r for r in read(H/"duty-return/verified.json")["bindings"]if r["quest"]==A]
    assert [previous[k]for k in ("sequence","cfc","content","instanceZone")]==[4,789,83,970]
    assert previous["area"]["pc"]==311 and not previous["area"]["needsSeqZero"] and previous["area"]["territory"]==963
    start=code["OnScene00013"]
    assert "AWAHEEN"in start[347][3] and start[648][3]=="ScreenImage" and tab[start[649][3]]==998
    assert start[656][3]=="LogMessageContentOpen" and tab[start[657][3]]==83
    entry,=[r for r in read(H/"duty-dawn-bindings/verified.json")["chains"]if r["quest"]==A]
    assert [entry[k]for k in ("level","eobj","handler","arraySlot","guide","slot")]==[8951468,2012228,854519,0,1900789,25]
    assert u.native("EObj",{2012228})[2012228]["Column9"]==854519
    handler=u.native("ArrayEventHandler",{854519})[854519]
    assert [handler[f"Column{i}"]for i in (0,1)]==[1900789,721668]
    assert u.native("CustomTalk",{721668})[721668]["Column2"]=="CmnDefSdsEntrance_00772"
    assert u.native("InstanceContentGuide",{1900789})[1900789]["Column0"]==83
    cfc=c.terms.rows("ContentFinderCondition",["Content","ContentLinkType","TerritoryType"],{789})[789]
    assert cfc==dict(Content=83,ContentLinkType=1,TerritoryType=970)
    ic=c.terms.rows("InstanceContent",roles.FIELDS,{83})[83]
    assert [ic[k]for k in roles.FIELDS]==[33,0,30200,30212,0,789]
    sub=roles.subrows("ContentTodo",{33})[33]
    assert [r["values"][1]for r in sub]==list(range(30200,30206))
    assert all(r["values"][0]==6 and r["values"][3]==r["sub"]for r in sub)
    texts=u.native("InstanceContentTextData",set(range(30200,30206)))
    name=u.native("BNpcName",{10719})[10719]["Column0"]
    assert texts[30205]["Column0"]=="打倒"+name
    old,=[r for r in read(H/"duty-identity/verified.json")["rows"]if r["cfc"]==789]
    pair,=[v for v in old["pairs"]if v["tcName"]==name]
    assert (old["territory"],pair["nameId"],pair["baseId"])==(970,10719,13291)
    assert u.native("BNpcBase",{13291})[13291]["Column5"]==pair["model"]
    hint,=[r["remaining_consumers"][0]["known_step_fields"]for r in ref["steps"]if r["sequence"]==4]
    assert hint["DutyOptions"]["ContentFinderConditionId"]==789 and hint["TerritoryId"]==957
    menu=[]
    for n in range(28,34):
        v=code[f"OnScene{n:05}"]
        p=41 if n in (28,32) else 35
        assert v[3][3]=="Menu" and v[p][3]=="OpenDawnUI"
        menu.append(dict(scene=n,openPC=p))
    return dict(entry=entry,area=previous["area"],display=[13,998,83],menu=menu,handlerTalk=721668,
                todo=33,objectiveTexts=[r["values"][1]for r in sub],name=name,candidate=pair,
                dispatch="OPEN",placement="OPEN",physicalRequired="OPEN")


def choices(t,d,paid):
    options=[]
    items=u.native("Item",{5765,5766,5770,5825})
    reward=d["rewards"]
    assert reward["expFactor"]==t["ExpFactor"]==400 and reward["gil"]==t["GilReward"]==3000
    assert not reward["items"] and len(reward["optionalItems"])==4
    for n,i in enumerate((5765,5766,5770,5825)):
        count=1 if n==3 else 2
        assert [t[f"{k}[{n}]"]for k in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]==[i,count,False]
        item=dict(itemId=i,name=items[i]["Column0"],count=count,hq=False)
        assert reward["optionalItems"][n]==item
        options.append(item)
    assert not t["OptionalItemReward[4]"]
    return dict(**paid,choices=options,gil=3000,wireIndex="OPEN")


def movies(tab,code):
    out=[]
    for scene,pc,k,zone in [(4,2,2656,957),(41,9,2657,970)]:
        a=code[f"OnScene{scene:05}"]
        assert a[pc][3]=="PlayCutScene" and tab[a[pc+1][3]]==k
        cut=read(u.ROOT/f"data/story/cutscenes/{k}.json")
        assert cut["playedByQuests"]==[A] and cut["cutb"]=="cut/"+u.native("Cutscene",{k})[k]["Column0"]+".cutb"
        path=(ARCH/cut["raw"]).resolve()
        assert (ARCH/"raw/cutb").resolve() in path.parents
        raw=path.read_bytes()
        bg,=cut["level"]
        assert len(raw)==cut["bytes"] and bg.encode() in raw
        assert bg==c.terms.rows("TerritoryType",["Bg"],{zone})[zone]["Bg"]
        out.append(dict(scene=scene,pc=pc,cut=k,background=zone,sha256=sha256(raw).hexdigest()))
    return out


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    result=extract()
    (HERE/"verified.json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    print(list(result["quests"]),[v["zone"]for v in result["areas"]["arrivals"]],result["hall"]["destination"],
          [r["itemId"]for r in result["reward"]["choices"]],result["dispatch"])
