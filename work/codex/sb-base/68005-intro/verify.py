"""68005 boarding, separate area triggers and the 68006 offer. Static data, no service or game execution."""
import gzip
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
H=HERE.parents[1]/"expansion-handoff"
Q=68005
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


A,B=68005,68006
spec=importlib.util.spec_from_file_location("receivers",H/"duty-receivers/verify.py")
rc=importlib.util.module_from_spec(spec)
spec.loader.exec_module(rc)


def extract():
    defs={q["questId"]:q for fp in sorted(HERE.parent.glob("*definitions*/*definitions.patch"))
          for q in links.added_json(fp)["quests"] if q["questId"] in (A,B)}
    tc=u.native("Quest",{A,B})
    seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
    assert seqs["SEQ_FINISH"]==255 and "SEQ_0" not in seqs
    meta=read(H/"objective-args/sources.json")
    with gzip.open(c.branch.ROUTES,"rt",encoding="utf8") as fd:
        refs={r["quest_id"]:(i,r) for i,s in enumerate(fd,1) if (r:=json.loads(s))["quest_id"] in tc}
    places={6847898,6844570,6844573,6848180,6848073,6957924,6957931,6848341,10191415,6848152,6848147,
            6880112,6842848,6842874,6848151,6848150,6880137,*range(6842855,6842859),*range(6905627,6905631)}
    levels=u.native("Level",places,{"Object","Type","Territory"})
    def check(lid,obj,zone,kind=8):
        v=levels[lid]
        assert (v["Object"],v["Territory"],v["Type"])==(obj,zone,kind)
    tabs={}
    ops={}
    scripts={}
    texts={}
    out={}
    for q,prev,issuer,start,area,end,loc,slot,actor,gil,n,pc,reward in [
        (A,68004,1020436,6847898,156,1020454,6848152,28,"ACTOR14",4358,1,57,29),
        (B,A,1020450,6848147,628,1020460,6842874,12,"ACTOR12",688,2,10,15)]:
        t,d=tc[q],defs[q]
        assert not d["enabled"] and t["Expansion"]==2 and t["ClassJobLevel[0]"]==d["level"]==61
        assert t["ClassJobCategory0"]==d["requirements"]["categoryId"]==142 and t["PreviousQuestJoin"]==1
        assert [t[f"PreviousQuest[{i}]"] for i in range(3)]==[prev,0,0] and d["requirements"]["previous"]==[prev]
        assert (t["IssuerStart"],t["IssuerLocation"],t["TargetEnd"])==(issuer,start,end)
        assert d["rewards"]["gil"]==t["GilReward"]==gil and not d["rewards"]["items"] and t["OtherReward"]==0
        assert links.targets(d["steps"][0])==[issuer] and links.targets(d["steps"][-1])==[end]
        check(start,issuer,area)
        check(loc,end,628)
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
        fs=scripts[q]=registered(raw)
        code=ops[q]={k:u.instructions(f) for k,f in fs.items()}
        tab=tabs[q]=u.params(t,"QuestParams",50,"ScriptArg")
        assert tab["ACTOR0"]==issuer and tab[actor]==end and "SEQ_0" not in tab
        _,trace=links.functions(d,src)
        texts[q]={k:v for i,k,v in read(ARCH/trace["textTable"])["rows"]}
        assert not any("CancelEventScene" in f.consts or "Menu" in f.consts for f in fs.values())
        assert code["OnScene00000"][3:14]==[
            ("SELF",3,0,"QuestOffer"),("MOVE",5,2,0),("MOVE",6,1,0),("CALL",3,4,2),
            ("TEST",3,0,0),("JMP",0,12,0),("LOADK",3,1,0),("RETURN",3,2,0),("JMP",0,14,0),
            ("LOADK",3,0,0),("RETURN",3,2,0)]
        assert code[f"OnScene{n:05d}"][pc][3]=="QuestAccepted"
        ends={k:rc.endpoint(fs[k],seqs,tab,actor) for k in ("IsAcceptEvent","IsAnnounce")}
        assert all(r["stagePC"] is not None and r["needsZero"]==(q==B) for r in ends.values())
        _,paid=rc.script(raw)
        assert paid["scene"]==reward
        route=[]
        steps={x["seq"]:x for x in d["steps"]}
        for s,key,npc,lid,zone,index in ([(1,"ACTOR1",1020439,6844570,129,0),(3,"ACTOR6",1020447,6848073,680,11)]
                                        if q==A else [(0,"ACTOR0",1020450,6848147,628,None),
                                                     (1,"ACTOR7",1020455,6842848,628,6)]):
            check(lid,npc,zone)
            assert tab[key]==npc and links.targets(steps[s])==[npc]
            if s:
                assert c.listener(t,ref,s,npc)["slot"]==index and t[f"TodoParams[{s-1}].ToDoLocation[0]"]==lid
                assert any(r["sequence"]==s and r["interaction"]=="Interact" and
                           r["remaining_consumers"][0]["actor_id"]==npc for r in ref["steps"])
            gates={k:post.branch(fs[k],s,key,seqs,tab) for k in ("IsAcceptEvent","IsAnnounce")}
            route.append(dict(stage=s,npc=npc,zone=zone,level=lid,slot=index,conditions=gates))
        if q==A:
            assert steps[2]["type"]=="unresolved" and links.targets(steps[2])==[1020442]
            _,pairs=c.director(raw,tab,seqs)
            assert pairs=={4:dict(pc=6,constant="INSTANCEDUNGEON0",content=52)}
            for k in ends:
                a=code[k]
                assert "SEQ_0" not in fs[k].consts and c.old.selector(a,5,6)==("SEQ_1",53)
            assert c.listener(t,ref,255,1020450)["slot"]==29
        out[q]=dict(raw=src["raw"],sha256=src["sha256"],r10Line=line,issuer=issuer,issuerLevel=start,
                    issuerSlot=None,acceptScene=n,acceptedPC=pc,route=route,end=end,level=loc,slot=slot,
                    finish=ends,reward=paid,gil=gil)
    names={r[0]:r[1] for r in read(ARCH/"tables/ENpcResident.json")["rows"]}
    assert len({names[n] for n in (1020442,1023076,1021740,1019542)})==1
    assert names[1020447]==names[1020454]=="卡爾瓦蘭" and names[1020455]==names[1020460]=="漢考克"
    optional=[(tc[A][f"OptionalItemReward[{j}]"],tc[A][f"OptionalItemCountReward[{j}]"],
               tc[A][f"OptionalItemIsHQReward[{j}]"]) for j in range(4)]
    assert optional==[(18070,1,True),(18082,1,True),(18088,1,True),(5668,3,False)]
    assert optional==[(v["itemId"],v["count"],v["hq"]) for v in defs[A]["rewards"]["optionalItems"]]
    return dict(quests=out,optional=optional,boarding=boarding(tc[A],tabs[A],ops[A],scripts[A],refs[A][1],texts[A],check),
                travel=travel(tc[A],tabs[A],ops[A],refs[A][1],check),
                after=next_quest(tabs[B],ops[B],refs[B][1],check),dispatch="OPEN",enabled=False)


def boarding(t,tab,ops,fs,ref,text,check):
    check(6844573,1020442,129)
    check(6957924,1023076,680)
    check(6880112,1021740,628)
    assert tab["ACTOR5"]==1020442 and tab["ACTOR9"]==1023076 and tab["ACTOR19"]==1021740
    assert [c.listener(t,ref,s,1020442)["slot"] for s in [1,2,3,4,5,255]]==[4,6,12,17,26,34]
    assert [c.listener(t,ref,s,1023076)["slot"] for s in [3,4,5]]==[15,22,27]
    assert c.listener(t,ref,255,1021740)["slot"]==33
    a,b=ops["IsAcceptEvent"],ops["IsAnnounce"]
    assert a[80:86]==c.callbacks.plain("ACTOR5",True,86,322)
    assert b[62:68]==c.callbacks.plain("ACTOR5",False,68,262)
    assert b[56:62]==c.callbacks.plain("BASE_ID_TERRITORY_TYPE",True,62,262)
    # LT uses RK, which the shared decoder does not normalize for this opcode.
    reentry=[]
    for j,key,s in [(134,"ACTOR5",3),(173,"ACTOR5",4),(254,"ACTOR5",5),(266,"ACTOR9",5)]:
        assert a[j][3]==key and a[j+3][3]=="GetQuestUI8AL" and a[j+6]==("LT",1,7,260)
        assert fs["IsAcceptEvent"].consts[260-256]==1
        assert a[j+7:j+11]==[("JMP",0,j+9,0),("LOADBOOL",7,0,1),("LOADBOOL",7,1,0),("RETURN",7,2,0)]
        reentry.append(dict(stage=s,base=tab[key],pc=j,ui8alBelow=1))
    title=ops["OnScene00008"][15][3]
    r,=[x for x in ref["steps"] if x["sequence"]==2]
    assert r["remaining_consumers"][0]["actor_id"]==1020442
    assert r["remaining_consumers"][1]["value"]==[dict(Prompt=title,Type="YesNo",Yes=True)]
    assert "慘境號" in text[title]
    scenes=sorted(int(k[7:]) for k,f in fs.items() if "YesNo" in f.consts)
    assert scenes==[8,14,18,27,35]
    for n in scenes:
        f=ops[f"OnScene{n:05d}"]
        assert f[3][2:4]==(2,"Talk")
        assert f[14:20]==[("SELF",3,0,"YesNo"),("GETTABLE",5,0,title),("LOADNIL",6,7,0),
                         ("GETTABLE",8,0,"DEFAULT_NO"),("CALL",3,6,2),("RETURN",3,2,0)]
        assert ("出港準備" if n==8 else "已經出港") in text[f[6][3]]
        if n!=8:
            assert f==ops["OnScene00014"]
    assert "ALPHINAUD" in ops["OnScene00002"][12][3]
    return dict(deckhand=1020442,level=6844573,zone=129,slot=6,actorAcceptPC=80,actorAnnouncePC=62,
                firstHint=8,reboardHints=scenes[1:],prompt=title,defaultNo=True,reentryChecks=reentry)


def travel(t,tab,ops,ref,check):
    a=ops["IsAcceptEvent"]
    areas=[]
    for s,j,slot,key,zone,lid in [(2,56,5,"TERRITORYTYPE0",680,6848180),(5,230,25,"TERRITORYTYPE1",628,10191415)]:
        check(lid,0,zone,51)
        assert t[f"TodoParams[{s-1}].ToDoLocation[0]"]==lid and c.listener(t,ref,s,5020000)["slot"]==slot
        assert tab[key]==zone and a[j-3][3]==f"SEQ_{s}"
        assert a[j:j+20]==[
            ("GETTABLE",7,0,"BASE_ID_TERRITORY_TYPE"),("EQ",0,3,7),("JMP",0,j+24,0),
            ("GETTABLE",7,0,"OBJ_KIND_PC"),("EQ",0,2,7),("JMP",0,j+21,0),
            ("SELF",7,0,"GetCurrentTerritoryType"),("CALL",7,2,2),("GETTABLE",8,0,key),
            ("EQ",0,7,8),("JMP",0,322,0),("SELF",8,1,"GetQuestBitFlag8"),("MOVE",10,5,0),
            ("LOADK",11,1,0),("CALL",8,4,2),("EQ",1,8,False),("JMP",0,j+18,0),
            ("LOADBOOL",8,0,1),("LOADBOOL",8,1,0),("RETURN",8,2,0)]
        assert a[j+15][3] is False
        areas.append(dict(stage=s,pc=j,zone=zone,level=lid,slot=slot,bit=1))
    check(6957931,2008161,680,45)
    check(6848341,0,1142,51)
    entry,=[e for e in read(H/"duty-dawn-bindings/verified.json")["chains"] if e["quest"]==A]
    assert (entry["stage"],entry["cfc"],entry["content"],entry["instanceZone"],entry["eobj"],
            entry["guide"],entry["level"])==(4,238,52,1142,2008161,1900688,6957931)
    assert c.listener(t,ref,4,5010000)["slot"]==16
    old,=[e for e in read(H/"duty-return/verified.json")["bindings"] if e["quest"]==A]
    assert old["area"]["territory"]==628 and old["area"]["pc"]==230
    for n,keys,ids in [(7,["CUT_SCENE_N_01","CUT_SCENE_N_02"],[1398,1399]),
                        (26,["CUT_SCENE_N_03","CUT_SCENE_N_04"],[1400,1401])]:
        f=ops[f"OnScene{n:05d}"]
        assert [f[i][3] for i in (7,13)]==["PlayCutScene"]*2
        assert [f[i][3] for i in (8,14)]==keys and [tab[k] for k in keys]==ids
    a=ops["OnScene00013"]
    pcs=[21,45,61,85]
    assert [i for i,x in enumerate(a) if x[0]=="SELF" and x[3]=="CreateCharacter"]==pcs
    created=[tab[a[j+1][3]] for j in pcs]
    assert created==[1011887,1019541,1018509,1019542]
    assert a[1010][3]=="ScreenImage" and tab[a[1011][3]]==491
    assert a[1016][3]=="LogMessageContentOpen" and tab[a[1017][3]]==52
    return dict(areas=areas,entry=entry,returnEvidence=old,scene13Actors=created,opening=[491,52])


def next_quest(tab,ops,ref,check):
    cast=[]
    for n,pcs,start,actors in [(1,[22,36,45,54,63],0,[1020453,1020451,1020452,1020454,1021740]),
                               (9,[0,3,6,9],5,list(range(1020456,1020460))),
                               (15,[0,3,6,9],9,list(range(1022347,1022351)))]:
        a=ops[f"OnScene{n:05d}"]
        assert [j for j,x in enumerate(a) if x[0]=="SELF" and x[3]=="BindCharacter"]==pcs
        for i,(pc,base) in enumerate(zip(pcs,actors),start):
            k=f"BIND_ACTOR_{i}"
            assert a[pc+1][3]==k
            check(tab[k],base,628)
            cast.append(dict(scene=n,pc=pc,level=tab[k],base=base))
    a=ops["OnScene00002"]
    assert a[2][3]=="PlayCutScene" and tab[a[3][3]]==1402 and a[10][3]=="QuestAccepted"
    hints=[s["remaining_consumers"][0]["known_step_fields"] for s in ref["steps"]
           if s["sequence"]==255 and s["interaction"].startswith("Attune")]
    assert [(x["InteractionType"],x["TerritoryId"]) for x in hints]==[("AttuneAethernetShard",628),("AttuneAetheryte",628)]
    assert hints[0]["AethernetShard"]=="[Kugane] Shiokaze Hostelry" and hints[1]["Aetheryte"]=="Kugane"
    nodes=u.native("Aetheryte",{111,112})
    names={r[0]:r[1] for r in read(ARCH/"tables/PlaceName.json")["rows"]}
    assert all(n["Column10"]==628 for n in nodes.values())
    assert names[nodes[111]["Column8"]]=="黃金港" and names[nodes[112]["Column9"]]=="潮風亭前"
    return dict(bindings=cast,cutscene=1402,optionalHints=[112,111],attunementRequired="OPEN")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    result=extract()
    (HERE/"verified.json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    print(list(result["quests"]),result["boarding"]["firstHint"],[r["zone"] for r in result["travel"]["areas"]],
          result["travel"]["opening"],len(result["after"]["bindings"]),result["dispatch"])
