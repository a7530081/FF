"""67196 objective, transfer, event trade and the 67197 offer. Static data, no service or game execution."""
import gzip
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
H=HERE.parents[1]/"expansion-handoff"
Q=67196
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


A,B=67196,67197
spec=importlib.util.spec_from_file_location("receivers",H/"duty-receivers/verify.py")
rc=importlib.util.module_from_spec(spec)
spec.loader.exec_module(rc)


def extract():
    records=[q for fp in sorted(HERE.parent.glob("*definitions*/*definitions.patch"))
             for q in links.added_json(fp)["quests"] if q["questId"] in (A,B)]
    defs={r["questId"]:r for r in records}
    assert len(records)==len(defs)==2
    tc=u.native("Quest",{A,B})
    meta=read(H/"objective-args/sources.json")
    seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
    assert seqs["SEQ_FINISH"]==255 and "SEQ_0" not in seqs
    with gzip.open(c.branch.ROUTES,"rt",encoding="utf8") as source:
        refs={r["quest_id"]:(i,r) for i,s in enumerate(source,1) if (r:=json.loads(s))["quest_id"] in tc}
    levels=u.native("Level",{5851082,5851085,5851088,5822037,5860254,5860255,5860256,5860265,5860268,
                             5865395,10181323,5860123,5860124,5853388,5860710,5860592,5822097,5851087},
                    {"Type","Object","Territory"})
    def check(lid,npc,zone,kind=8):
        r=levels[lid]
        assert (r["Object"],r["Territory"],r["Type"])==(npc,zone,kind)
    details={}
    tables={}
    code={}
    duty=None
    for q,nid,target,sym,slot,zone,lid,acceptScene,acceptedPC,rewardScene in (
            (A,"HeaVna611_01660",1012138,"ACTOR0",24,463,5851082,1,7,26),
            (B,"HeaVna612_01661",1013163,"ACTOR7",6,419,5860592,2,0,9)):
        d,t=defs[q],tc[q]
        assert d["nativeId"]==nid and not d["enabled"] and t["Expansion"]==1
        assert t["ClassJobCategory0"]==d["requirements"]["categoryId"]==142
        assert t["ClassJobLevel[0]"]==d["level"]==59 and t["PreviousQuestJoin"]==1
        assert d["requirements"]["previous"]==[q-1]
        assert [t[f"PreviousQuest[{i}]"] for i in range(3)]==[q-1,0,0]
        assert (t["IssuerStart"],t["IssuerLocation"],t["TargetEnd"])==(1012138,5851082,target)
        assert d["rewards"]["gil"]==t["GilReward"]==(5000 if q==A else 737)
        assert t["OtherReward"]==(2 if q==A else 0) and not d["rewards"]["items"] and not d["rewards"]["optionalItems"]
        check(lid,target,zone)
        line,ref=refs[q]
        assert not ref["official_server_progression_verified"]
        src=meta[str(q)]
        path=(ARCH/src["raw"]).resolve()
        assert (ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
        raw=path.read_bytes()
        assert sha256(raw).hexdigest()==src["sha256"] in ref["callback_source_hashes"]
        fs=registered(raw)
        ops=code[q]={k:u.instructions(f) for k,f in fs.items()}
        tab=tables[q]=u.params(t,"QuestParams",50,"ScriptArg")
        assert tab["ACTOR0"]==1012138 and tab[sym]==target and "SEQ_0" not in tab
        def contains(stage,obj):
            return [i for i in range(64) if t[f"QuestListenerParams[{i}].Listener"]==obj and
                    t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
        assert contains(0,1012138)==[]
        assert c.listener(t,ref,255,target)["slot"]==slot
        end={name:rc.endpoint(fs[name],seqs,tab,sym) for name in ("IsAcceptEvent","IsAnnounce")}
        assert all(r["needsZero"] and r["stagePC"] is not None for r in end.values())
        assert not any(set(f.consts)&{"Menu","YesNo","CancelEventScene"} for f in fs.values())
        assert ops["OnScene00000"][3:14]==[
            ("SELF",3,0,"QuestOffer"),("MOVE",5,2,0),("MOVE",6,1,0),("CALL",3,4,2),
            ("TEST",3,0,0),("JMP",0,12,0),("LOADK",3,1,0),("RETURN",3,2,0),("JMP",0,14,0),
            ("LOADK",3,0,0),("RETURN",3,2,0)]
        assert ops[f"OnScene{acceptScene:05d}"][acceptedPC][3]=="QuestAccepted"
        _,reward=rc.script(raw)
        assert reward["scene"]==rewardScene
        stages=({0:("ACTOR0",1012138,None,5851082,463,0),1:("ACTOR0",1012138,3,5851082,463,5),
                 2:("ACTOR3",1012426,7,5860256,463,9),3:("ACTOR4",1012427,11,5860268,399,13)}
                if q==A else {0:("ACTOR0",1012138,None,5851082,463,0),1:("ACTOR3",1012422,2,5860123,399,5),
                              2:("ACTOR5",1012380,4,5853388,418,7)})
        route=[]
        plan={v["seq"]:v for v in d["steps"]}
        assert list(plan)==([0,1,2,3,4,5,255] if q==A else [0,1,2,255])
        for s,(key,npc,sub,loc,area,n) in stages.items():
            check(loc,npc,area)
            assert tab[key]==npc and links.targets(plan[s])==[npc]
            action="Interact" if s else "AcceptQuest"
            assert any(r["sequence"]==s and r["interaction"]==action and
                       any(y.get("actor_id")==npc for y in r["remaining_consumers"]) for r in ref["steps"])
            if s:
                assert c.listener(t,ref,s,npc)["slot"]==sub and t[f"TodoParams[{s-1}].ToDoLocation[0]"]==loc
            gates={name:post.branch(fs[name],s,key,seqs,tab) for name in ("IsAcceptEvent","IsAnnounce")}
            assert all(r["pc"] is not None for r in gates.values())
            route.append(dict(stage=s,npc=npc,level=loc,zone=area,slot=sub,sceneHint=n,branches=gates))
        assert links.targets(plan[255])==[target]
        assert any(r["sequence"]==255 and r["interaction"]=="CompleteQuest" and
                   any(y.get("actor_id")==target for y in r["remaining_consumers"]) for r in ref["steps"])
        details[q]=dict(raw=src["raw"],sha256=src["sha256"],r10Line=line,route=route,offerPC=3,
                        acceptedScene=acceptScene,acceptedPC=acceptedPC,receiver=target,level=lid,
                        area=zone,slot=slot,receiverBranches=end,reward=reward,gil=t["GilReward"])
        if q==A:
            duty=c.director(raw,tab,seqs)
            assert [contains(s,1012138) for s in (0,1,2,3,4,5,255)]==[[],[3],[8],[14],[19],[23],[24]]
            assert [contains(s,1012426) for s in (0,1,2)]==[[2],[6],[7]]
            assert [contains(s,1012427) for s in (3,4)]==[[11],[18]]
    cuts=[]
    for q,n,pc,key,number in [(A,1,2,"CUT_SCENE_N_01",883),(A,21,2,"CUT_SCENE_N_02",884),
                              (A,21,8,"CUT_SCENE_N_03",885),(B,1,2,"CUT_SCENE_N_01",886),(B,9,2,"CUT_SCENE_N_02",887)]:
        a=code[q][f"OnScene{n:05d}"]
        assert a[pc][3]=="PlayCutScene" and a[pc+1][3]==key and tables[q][key]==number
        cuts.append([q,n,pc,number])
    cast=[]
    names={r[0]:r[1] for r in read(ARCH/"tables/ENpcResident.json")["rows"]}
    for q,n,pc,key,level,npc,area in [(A,26,0,"QST_ACTOR0",5860254,1012424,463),(A,26,4,"QST_ACTOR1",5860255,1012425,463),
                                    (B,5,0,"QST_ACTOR0",5860124,1012423,399),(B,7,77,"LOC_ACTOR2",5860710,1013167,418)]:
        a=code[q][f"OnScene{n:05d}"]
        assert a[pc][3]=="BindCharacter" and a[pc+1][3]==key and tables[q][key]==level
        check(level,npc,area)
        cast.append([q,n,pc,key,level,npc])
    locals_=[]
    for i,base in enumerate((1011887,1011889)):
        assert names[base]==names[1012424+i] and base!=1012424+i
        a=code[A]["OnScene00009"]
        assert a[3*i][3]=="InvisibleStandCharacter" and a[3*i+1][3]==f"ACTOR{i+1}"
        assert tables[A][f"ACTOR{i+1}"]==1012424+i
        for q,n,pc in [(A,9,6+15*i),(B,7,18*i)]:
            f=code[q][f"OnScene{n:05d}"]
            assert f[pc][3]=="CreateCharacter" and f[pc+1][3]==f"LOC_ACTOR{i}" and tables[q][f"LOC_ACTOR{i}"]==base
            locals_.append([q,n,pc,base])
    texts={}
    for q,n,prefix in [(A,5,"MATOYA_000_010"),(A,9,"MAGICALBROOM01660_000_020"),(A,13,"MAGICALBROOM01660_000_030"),
                       (B,5,"ALPHINAUD_000_000"),(B,7,"AYMERIC_000_010")]:
        a=code[q][f"OnScene{n:05d}"]
        key=next(t[3] for t in a if t[0]=="GETTABLE" and str(t[3]).startswith("TEXT_"))
        assert key.endswith(prefix)
        texts[f"{q}/{n}"]=key
    return dict(quests=details,cutscenes=cuts,bindings=cast,temporary=locals_,firstText=texts,
                instance=instance(tc[A],tables[A],code[A],duty,refs[A][1],check),
                travel=travel(tc[A],refs[A][1],levels,check),trade=trade(tables[A],code[A]),
                seqZero="OPEN",dispatch="OPEN",enabled=False)


def instance(t,tab,ops,duty,ref,check):
    a=ops["OnScene00013"]
    for pc,method,key,val in [(31,"ScreenImage","UNLOCK_DUNGEON_LIBRARY_OF_THE_ANCIENTS",308),
                              (37,"LogMessageContentOpen","INSTANCEDUNGEON0",31)]:
        assert a[pc][3]==method and a[pc+1][3]==key and tab[key]==val
    entry,=[e for e in read(H/"duty-dawn-bindings/verified.json")["chains"] if e["quest"]==A]
    assert (entry["stage"],entry["cfc"],entry["content"],entry["instanceZone"],entry["eobj"],
            entry["guide"],entry["level"])==(4,31,31,1109,2005424,1900620,5860265)
    assert [(e["guide"],e["content"]) for e in entry["guideOptions"]]==[(1900620,31),(1900665,47)]
    check(5860265,2005424,399,45)
    check(5865395,0,1109,51)
    check(10181323,0,399,51)
    assert [t[f"TodoParams[{i}].ToDoLocation[0]"] for i in range(3,6)]==[5865395,10181323,5851082]
    prior,=[r for r in read(H/"duty-return/verified.json")["bindings"] if r["quest"]==A]
    assert duty==(prior["function"],{4:dict(pc=6,constant="INSTANCEDUNGEON0",content=31)})
    assert c.listener(t,ref,4,5010000)["slot"]==15 and c.listener(t,ref,5,5020000)["slot"]==20
    a=ops["IsAcceptEvent"]
    assert c.old.selector(a,206,6)==("SEQ_5",251) and c.old.selector(a,209,3)==("BASE_ID_TERRITORY_TYPE",233)
    assert a[212:215]==[("GETTABLE",7,0,"OBJ_KIND_PC"),("EQ",0,2,7),("JMP",0,230,0)]
    assert a[215][3]=="GetCurrentTerritoryType" and a[217][3]=="TERRITORYTYPE0" and tab["TERRITORYTYPE0"]==399
    assert a[220][3]=="GetQuestBitFlag8" and a[222]==("LOADK",11,1,0) and a[224][3] is False
    wind=c.terms.rows("AetherCurrent",["Quest"])
    assert [k for k,r in wind.items() if r["Quest"] in (A,B)]==[2818078] and wind[2818078]["Quest"]==A
    g=c.terms.rows("AetherCurrentCompFlgSet",["Territory","AetherCurrents[0]"],{3})[3]
    assert g["Territory"]==399 and g["AetherCurrents[0]"]==2818078
    return dict(entry=entry,returnEvidence=prior,openingScene=13,image=308,current=2818078,group=3,slot=0,zone=399)


def travel(t,ref,levels,check):
    others=[r for r in ref["steps"] if r["sequence"]==3 and r["interaction"]=="AcceptQuest"]
    assert len(others)==1 and others[0]["remaining_consumers"][0]["actor_id"]==1012141 and not others[0]["gate_ids"]
    assert all(t[f"QuestListenerParams[{i}].Listener"]!=1012141 for i in range(64))
    check(5851085,1012141,463)
    starters={q:r["PreviousQuest[0]"] for q,r in u.native("Quest",None,{"IssuerStart","PreviousQuest[0]"}).items()
              if r["IssuerStart"]==1012141}
    assert starters=={67502:67195,67506:67503,67507:67195}
    objs=u.native("EObj",{2005336,2005337,2005424})
    assert [objs[k]["Column9"] for k in [2005336,2005337,2005424]]==[852842,131202,852829]
    handlers=u.native("ArrayEventHandler",{852842})[852842]
    assert [handlers[f"Column{i}"] for i in (0,1)]==[1703951,131201]
    warps=u.native("Warp",{131201,131202})
    path=[]
    for stage,obj,loc,zone,key,where,dest,label in [(3,2005337,5851088,463,131202,399,5822097,"離開"),
                                                   (255,2005336,5822037,399,131201,463,5851087,"進入")]:
        check(loc,obj,zone,45)
        r,=[s for s in ref["steps"] if s["sequence"]==stage and s["interaction"]=="Interact"
            and any(x.get("actor_id")==obj for x in s["remaining_consumers"])]
        assert any(x["field"]=="TargetTerritoryId" and x["value"]==where for x in r["remaining_consumers"])
        row=warps[key]
        assert row["Column1"]==where and row["Column0"]==dest and label+"瑪托雅的洞穴" in row["Column11"]
        assert dest not in levels
        path.append(dict(stage=stage,eobj=obj,level=loc,zone=zone,warp=key,target=where,rawDestination=dest,
                         destinationLevel="OPEN",required="OPEN"))
    return dict(otherIssuer=1012141,otherQuests=starters,warps=path)


def trade(tab,ops):
    assert tab["ITEM0"]==2001575 and u.native("EventItem",{2001575})[2001575]["Column0"]=="乙太收束器的論文"
    a=ops["GetEventItems"]
    for i in range(5):
        j=5+5*i
        assert a[j:j+5]==[("GETTABLE",4,0,f"SEQ_{i}"),("EQ",0,3,4),("JMP",0,j+5,0),
                          ("LOADBOOL",4,1,0),("JMP",0,51,0)]
    for pc,key,end in [(30,"SEQ_5",41),(41,"SEQ_FINISH",51)]:
        assert a[pc:pc+10]==[("GETTABLE",4,0,key),("EQ",0,3,4),("JMP",0,end,0),("LOADBOOL",4,1,0),
                            ("GETTABLE",5,0,"ITEM0"),("SELF",6,1,"GetQuestUI8BH"),("MOVE",8,2,0),("CALL",6,3,2),
                            ("LOADBOOL",7,0,0),("RETURN",5,4,0)]
    a=ops["getNpcTradeItemInfo"]
    assert a[27:37]==[("GETTABLE",6,0,"SEQ_FINISH"),("EQ",0,2,6),("JMP",0,52,0),("GETTABLE",6,0,"ACTOR0"),
                      ("EQ",0,3,6),("JMP",0,52,0),("NEWTABLE",6,14,0),("GETTABLE",7,0,"ITEM0"),
                      ("LOADK",8,1,0),("LOADBOOL",9,0,0)]
    assert a[37:48]==[("LOADK",reg,0,0) for reg in range(10,21)]
    assert a[48:52]==[("SETLIST",6,14,1),("SETTABLE",5,1,6),("GETTABLE",6,5,1),("RETURN",6,2,0)]
    a=ops["GetNpcTradeItems"]
    assert a[25][3]=="SEQ_FINISH" and a[28][3]=="ACTOR0" and a[38][3]==a[46][3]=="getNpcTradeItemInfo"
    a=ops["OnScene00025"]
    assert a[25][3]=="SetNpcTradeItem" and a[28][3]=="getNpcTradeItemInfo" and a[31][3]=="GetBaseId"
    assert a[37:47]==[("SELF",6,0,"NpcTrade"),("GETTABLE",8,0,"NPC_TRADE_INVENTORY_MODE_EVENT"),
                      ("LOADNIL",9,10,0),("MOVE",11,5,0),("CALL",6,6,2),("EQ",0,6,1),("JMP",0,46,0),
                      ("RETURN",6,2,0),("JMP",0,46,0),("RETURN",0,1,0)]
    a=ops["OnScene00026"]
    assert a[142:149]==[("TEST",5,0,0),("JMP",0,147,0),("SELF",7,0,"QuestCompleted"),("CALL",7,2,1),
                        ("JMP",0,149,0),("SELF",7,0,"CancelNpcTrade"),("CALL",7,2,1)]
    return dict(item=2001575,count=1,quantityGetter="GetQuestUI8BH",getterPC=[35,46],stages=[5,255],
                receiver=tab["ACTOR0"],tradeScene=25,tradePC=37,expectedResult=1,rewardScene=26,
                completePC=144,cancelPC=147,grantAndConsume="OPEN")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    result=extract()
    (HERE/"verified.json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    print(list(result["quests"]),result["instance"]["current"],result["trade"]["item"],
          [x["warp"] for x in result["travel"]["warps"]],result["dispatch"])
