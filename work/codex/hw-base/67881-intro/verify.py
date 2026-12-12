"""67881 objects and event trade, duty and the 67882 handoff. Static data, no service or game execution."""
import gzip
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
H=HERE.parents[1]/"expansion-handoff"
Q=67881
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


A,B=67881,67882
spec=importlib.util.spec_from_file_location("receivers",H/"duty-receivers/verify.py")
rc=importlib.util.module_from_spec(spec)
spec.loader.exec_module(rc)


from math import dist


def extract():
    ids={A,B}
    defs={q["questId"]:q for fp in sorted(HERE.parent.glob("*definitions*/*definitions.patch"))
          for q in links.added_json(fp)["quests"] if q["questId"] in ids}
    tc=u.native("Quest",ids)
    seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
    assert seqs["SEQ_FINISH"]==255 and "SEQ_0" not in seqs
    meta=read(H/"objective-args/sources.json")
    with gzip.open(c.branch.ROUTES,"rt",encoding="utf8") as fd:
        refs={r["quest_id"]:(i,r) for i,s in enumerate(fd,1) if (r:=json.loads(s))["quest_id"] in ids}
    intro={A:[
        (0,"ACTOR0",1016815,None,6433079,180,1),(1,"ACTOR3",1017865,2,6433683,180,4),
        (2,"EOBJECT1",2007415,8,6433678,180,11),(3,"EOBJECT2",2007416,14,6433679,180,18),
        (4,"EOBJECT4",2007459,22,6481000,180,29),(5,"ACTOR14",1018112,28,6481756,180,36),
        (6,"ACTOR17",1017739,31,6433088,180,40),(7,"ACTOR19",1017741,33,6433126,180,43)],
        B:[(0,"ACTOR0",1017744,None,6433133,180,1),(1,"ACTOR3",1006325,2,4260378,180,4),
           (2,"ACTOR4",1017728,6,6433061,180,9),(3,"ACTOR5",1017747,8,6433744,180,11),
           (5,"ACTOR7",1018368,14,6546619,212,17)]}
    places={s[4] for rows in intro.values() for s in rows}|{6433069,6433070,6433684,6433685,6481755,6481757,
        4374449,6437550,6445616,6446152,4148333,6433796,6480996,6481742,6481751}
    levels=u.native("Level",places,{"Type","Object","Territory","X","Y","Z","Radius"})
    def check(lid,obj,zone,kind=8):
        r=levels[lid]
        assert (r["Object"],r["Territory"],r["Type"])==(obj,zone,kind)
    out={}
    ops={}
    tabs={}
    text={}
    for q,gil,accepted,receiver,slot,loc,zone,actor,scene in [
            (A,1500,171,1017744,40,6433133,180,"ACTOR23",49),(B,1670,21,1017751,17,6433796,146,"ACTOR9",20)]:
        t,d=tc[q],defs[q]
        assert not d["enabled"] and t["Expansion"]==1 and t["ClassJobLevel[0]"]==d["level"]==60
        assert t["ClassJobCategory0"]==d["requirements"]["categoryId"]==142 and t["PreviousQuestJoin"]==1
        assert [t[f"PreviousQuest[{i}]"] for i in range(3)]==[q-1,0,0] and d["requirements"]["previous"]==[q-1]
        assert d["rewards"]["gil"]==t["GilReward"]==gil and not d["rewards"]["items"] and not d["rewards"]["optionalItems"]
        assert t["OtherReward"]==0 and t["TargetEnd"]==receiver
        line,ref=refs[q]
        assert not ref["official_server_progression_verified"]
        src=meta[str(q)]
        path=(ARCH/src["raw"]).resolve()
        assert (ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
        raw=path.read_bytes()
        assert sha256(raw).hexdigest()==src["sha256"] in ref["callback_source_hashes"]
        fs=registered(raw)
        code=ops[q]={k:u.instructions(v) for k,v in fs.items()}
        tab=tabs[q]=u.params(t,"QuestParams",50,"ScriptArg")
        _,trace=links.functions(d,src)
        text[q]={k:v for i,k,v in read(ARCH/trace["textTable"])["rows"]}
        assert not any({"YesNo","CancelEventScene","CancelNpcTrade"} & set(x.consts) for x in fs.values())
        assert "SEQ_0" not in tab
        assert code["OnScene00000"][3:14]==[
            ("SELF",3,0,"QuestOffer"),("MOVE",5,2,0),("MOVE",6,1,0),("CALL",3,4,2),
            ("TEST",3,0,0),("JMP",0,12,0),("LOADK",3,1,0),("RETURN",3,2,0),("JMP",0,14,0),
            ("LOADK",3,0,0),("RETURN",3,2,0)]
        assert code["OnScene00001"][accepted][3]=="QuestAccepted"
        plan={r["seq"]:r for r in d["steps"]}
        assert plan[5 if q==A else 3]["type"]=="unresolved"
        route=[]
        for s,key,obj,no,lid,area,n in intro[q]:
            assert links.targets(plan[s])==[obj] and tab[key]==obj
            check(lid,obj,area,45 if key.startswith("EOBJECT") else 8)
            if s:
                assert c.listener(t,ref,s,obj)["slot"]==no
                marker=t[f"TodoParams[{s-1}].ToDoLocation[0]"]
                assert marker==(6445616 if q==B and s==3 else lid)
                assert plan[s]["areaRows"][0]["rows"]==[marker]
            else:
                marker=None
                assert (t["IssuerStart"],t["IssuerLocation"])==(obj,lid)
                assert all(t[f"QuestListenerParams[{i}].Listener"]!=obj or
                           t[f"QuestListenerParams[{i}].ActorSpawnSeq"]!=0 for i in range(64))
            action="Interact" if s else "AcceptQuest"
            assert any(r["sequence"]==s and r["interaction"]==action and
                       any(x.get("actor_id")==obj for x in r["remaining_consumers"]) for r in ref["steps"])
            gates={k:post.branch(fs[k],s,key,seqs,tab) for k in ("IsAcceptEvent","IsAnnounce")}
            assert all(v["pc"] is not None for v in gates.values())
            route.append(dict(stage=s,base=obj,slot=no,level=lid,zone=area,marker=marker,sceneHint=n,events=gates))
        check(loc,receiver,zone)
        assert links.targets(plan[255])==[receiver] and c.listener(t,ref,255,receiver)["slot"]==slot
        assert any(r["sequence"]==255 and r["interaction"]=="CompleteQuest" and
                   any(x.get("actor_id")==receiver for x in r["remaining_consumers"]) for r in ref["steps"])
        endpoints={k:rc.endpoint(fs[k],seqs,tab,actor) for k in ("IsAcceptEvent","IsAnnounce")}
        assert all(r["stagePC"] is not None and r["needsZero"] for r in endpoints.values())
        _,reward=rc.script(raw)
        assert reward["scene"]==scene
        if q==A:
            _,pairs=c.director(raw,tab,seqs)
            assert pairs=={8:dict(pc=6,constant="INSTANCEDUNGEON0",content=20005)}
            assert sum(r["interaction"]=="WalkTo" and r["sequence"]==6 for r in ref["steps"])==6
        out[q]=dict(name=d["name"],raw=src["raw"],sha256=src["sha256"],r10Line=line,acceptedPC=accepted,
                    route=route,receiver=receiver,slot=slot,level=loc,zone=zone,finish=endpoints,reward=reward,gil=gil)
    return dict(quests=out,objects=objects(tc[A],tabs[A],ops[A],refs[A][1],text[A],check),
                trade=trade(ops[A],tabs[A]),cast=cast(ops,tabs,check),
                duty=duty(tc[A],refs[A][1],ops[A],tabs[A],check),
                follow=follow(tc[B],refs[B][1],ops[B],tabs[B],levels,check),seqZero="OPEN",dispatch="OPEN",enabled=False)


def objects(t,tab,code,ref,text,check):
    extra=[]
    for s,slot,idx,obj,lid in [(1,7,0,2007458,6480996),(3,18,3,2007460,6481742),(4,26,5,2007462,6481751)]:
        check(lid,obj,180,45)
        assert tab[f"EOBJECT{idx}"]==obj and c.listener(t,ref,s,obj)["slot"]==slot
        extra.append(dict(stage=s,base=obj,slot=slot,level=lid))
    names={r[0]:r[1] for r in read(ARCH/"tables/EObjName.json")["rows"]}
    assert names[2007415]==names[2007416]=="召喚用水晶" and names[2007459]=="指定地點"
    obj=u.native("EObj",{2007415,2007416,2007458,2007459,2007460,2007461,2007462})
    assert all(v["Column9"]==(0 if k==2007461 else A) for k,v in obj.items())
    assert tab["EVENT_ACTION_SEARCH"]==1 and tab["EVENT_ACTION_LOOKOUT_MIDDLE"]==50
    actions=u.native("EventAction",{1,50})
    assert [actions[i]["Column0"] for i in (1,50)]==["實行","張望"]
    assert not any(t[3] in ("EVENT_ACTION_SEARCH","EVENT_ACTION_LOOKOUT_MIDDLE")
                   for a in code.values() for t in a if t[0]=="GETTABLE")
    a=code["IsTargetingPossible"]
    b=code["GetGimmickState"]
    hidden=[]
    for s,no,key,base,i,j in [(3,21,"EOBJECT1",2007415,15,17),(4,27,"EOBJECT2",2007416,24,27)]:
        assert c.listener(t,ref,s,base)["slot"]==no
        assert a[i:i+8]==[("GETTABLE",7,0,f"SEQ_{s}"),("EQ",0,5,7),("JMP",0,i+9,0),("GETTABLE",7,0,key),
                         ("EQ",0,6,7),("JMP",0,52,0),("LOADBOOL",7,0,0),("RETURN",7,2,0)]
        assert b[j:j+9]==[("GETTABLE",7,0,f"SEQ_{s}"),("EQ",0,4,7),("JMP",0,j+10,0),("GETTABLE",7,0,key),
                         ("EQ",0,5,7),("JMP",0,56,0),("LOADBOOL",7,1,0),("LOADBOOL",8,0,0),("RETURN",7,3,0)]
        hidden.append(dict(stage=s,slot=no,base=base,targetingPC=i,gimmickPC=j))
    assert a[52:54]==[("LOADBOOL",7,1,0),("RETURN",7,2,0)]
    for name in ("IsAcceptEvent","IsAnnounce"):
        a=code[name]
        for i,k in [(89,0),(191,3),(209,1),(257,5),(263,2)]:
            assert a[i][3]==f"EOBJECT{k}" and a[i+3]==("LOADBOOL",7,int(name=="IsAcceptEvent"),0)
    cues={}
    for n,term in [(4,"水晶"),(11,"回收完成"),(18,"回收結束"),(28,"找不到"),(29,"沒有水晶"),(36,"水晶"),(37,"收到")]:
        key=next(v[3] for v in code[f"OnScene{n:05d}"] if v[0]=="GETTABLE" and str(v[3]).startswith("TEXT"))
        assert term in text[key]
        cues[n]=key
    assert code["OnScene00018"][49][3]=="CreateObject" and code["OnScene00018"][50][3]=="LCUT_EOBJ_1"
    assert tab["LCUT_EOBJ_1"]==2007461 and code["OnScene00018"][56][3]=="VISIBLE_HIDE"
    return dict(auxiliary=extra,previousTargets=hidden,temporary=2007461,cues=cues,actionSelection="OPEN")


def trade(code,tab):
    assert tab["ITEM0"]==2002012 and u.native("EventItem",{2002012})[2002012]["Column0"]=="召喚用水晶"
    a=code["GetEventItems"]
    assert [i for i,v in enumerate(a) if v[0]=="SELF" and v[3]=="GetQuestUI8BH"]==[20,31,42,53]
    for s,j in enumerate((15,26,37,48),2):
        assert a[j:j+10]==[("GETTABLE",4,0,f"SEQ_{s}"),("EQ",0,3,4),("JMP",0,j+11,0),("LOADBOOL",4,1,0),
                         ("GETTABLE",5,0,"ITEM0"),("SELF",6,1,"GetQuestUI8BH"),("MOVE",8,2,0),
                         ("CALL",6,3,2),("LOADBOOL",7,0,0),("RETURN",5,4,0)]
    a=code["getNpcTradeItemInfo"]
    assert a[23:33]==[("GETTABLE",6,0,"SEQ_5"),("EQ",0,2,6),("JMP",0,49,0),("GETTABLE",6,0,"ACTOR14"),
                      ("EQ",0,3,6),("JMP",0,64,0),("NEWTABLE",6,14,0),("GETTABLE",7,0,"ITEM0"),
                      ("LOADK",8,2,0),("LOADBOOL",9,0,0)]
    assert a[33:44]==[("LOADK",reg,0,0) for reg in range(10,21)]
    assert a[44:48]==[("SETLIST",6,14,1),("SETTABLE",5,1,6),("GETTABLE",6,5,1),("RETURN",6,2,0)]
    a=code["GetNpcTradeItems"]
    assert a[21][3]=="SEQ_5" and a[24][3]=="ACTOR14" and a[34][3]==a[42][3]=="getNpcTradeItemInfo"
    a=code["OnScene00036"]
    assert a[37][3]=="SetNpcTradeItem" and a[40][3]=="getNpcTradeItemInfo" and a[43][3]=="GetBaseId"
    assert a[49:59]==[("SELF",6,0,"NpcTrade"),("GETTABLE",8,0,"NPC_TRADE_INVENTORY_MODE_EVENT"),
                      ("LOADNIL",9,10,0),("MOVE",11,5,0),("CALL",6,6,2),("EQ",0,6,1),("JMP",0,58,0),
                      ("RETURN",6,2,0),("JMP",0,58,0),("RETURN",0,1,0)]
    return dict(stages=[2,3,4,5],item=2002012,quantityGetter="GetQuestUI8BH",quantity=2,receiver=1018112,
                tradeStage=5,tradeScene=36,tradePC=49,tradeResult=1,grantAndConsume="OPEN")


def cast(ops,tab,check):
    binds=[]
    for n,i,pcs in [(1,1,[0,3]),(11,3,[0,3,6]),(37,6,[0,3])]:
        for k,pc in enumerate(pcs,i):
            a=ops[A][f"OnScene{n:05d}"]
            assert a[pc][3]=="BindCharacter" and a[pc+1][3]==f"BIND_ACTOR_{k}"
            lid=tab[A][a[pc+1][3]]
            npc=[1017736,1017737,1017865,1017866,1017867,1018111,1018113][k-1]
            check(lid,npc,180)
            binds.append([n,pc,lid,npc])
    temps=[]
    for q,n,pcs,idx in [(A,18,[16,31,40,58],[0,1,2,0]),(A,29,[17,26,38,53],[2,1,0,0]),
                        (A,49,[20,29,41],[1,2,0]),(B,11,[2,33,54,70],[4,0,2,0]),
                        (B,15,[19,32,43,56,77,1202],[0,3,3,0,1,5])]:
        a=ops[q][f"OnScene{n:05d}"]
        assert [j for j,v in enumerate(a) if v[0]=="SELF" and v[3]=="CreateCharacter"]==pcs
        for i,j in zip(pcs,idx):
            assert a[i+1][3]==f"LOC_ACTOR{j}"
            temps.append([q,n,i,tab[q][a[i+1][3]]])
    for q in (A,B):
        for method,expected in [("BindCharacter",[1,11,37] if q==A else []),
                                ("CreateCharacter",[18,29,49] if q==A else [11,15])]:
            assert sorted(int(k[7:]) for k,a in ops[q].items() if k.startswith("OnScene") and
                          any(t[0]=="SELF" and t[3]==method for t in a))==expected
    return dict(bound=binds,created=temps)


def duty(t,ref,code,tab,check):
    assert t["TodoParams[7].ToDoLocation[0]"]==6437550 and c.listener(t,ref,8,5010000)["slot"]==36
    check(6437550,0,293,51)
    a=code["OnScene00041"]
    assert a[2][3]=="PlayCutScene" and a[3][3]=="NCUT_01" and tab["NCUT_01"]==1258
    entry,=[e for e in read(H/"duty-dawn-bindings/verified.json")["chains"] if e["quest"]==A]
    assert (entry["stage"],entry["cfc"],entry["content"],entry["instanceZone"],entry["eobj"],
            entry["guide"],entry["level"])==(8,60,20005,293,2002693,1900565,4374449)
    assert [(e["guide"],e["content"]) for e in entry["guideOptions"]]==[(1900565,20005),(1900571,20009)]
    check(4374449,2002693,180,45)
    old,=[e for e in read(H/"duty-return/verified.json")["bindings"] if e["quest"]==A]
    assert old["area"] is None and old["content"]==tab["INSTANCEDUNGEON0"]
    assert [t[f"TodoParams[{i}].ToDoCompleteSeq"] for i in range(9)]==[1,2,3,4,5,6,7,8,255]
    return dict(entry=entry,prior=old,cutscene=1258,areaStage=None)


def follow(t,ref,code,tab,levels,check):
    a=code["OnScene00005"]
    assert a[0:2]==[("LOADK",3,0,0),("LOADK",4,0,0)]
    for i,key,reg,q in [(2,"QUEST1",4,65580),(8,"QUEST2",3,66850)]:
        assert tab[key]==q and a[i:i+6]==[("SELF",5,1,"IsQuestCompleted"),("GETTABLE",7,0,key),
            ("CALL",5,3,2),("EQ",0,5,True),("JMP",0,i+6,0),("LOADK",reg,1,0)]
    assert a[16][3]==a[25][3]=="PlayCutScene" and [tab[a[i][3]] for i in (17,26)]==[1259,1260]
    assert a[19:21]==[("MOVE",9,4,0),("MOVE",10,3,0)]
    check(6445616,0,180,51)
    check(6446152,0,212,51)
    coords=lambda i:[levels[i][k] for k in "XYZ"]
    distance=dist(coords(6445616),coords(6433744))
    assert distance<levels[6445616]["Radius"]
    assert [r[0] for r in read(ARCH/"tables/Level.json")["rows"] if r[7]==1017747 and r[6]==8]==[6433744]
    assert t["TodoParams[3].ToDoLocation[0]"]==6446152 and tab["TERRITORYTYPE0"]==212
    assert c.listener(t,ref,4,5020000)["slot"]==12
    for k in ("IsAcceptEvent","IsAnnounce"):
        a=code[k]
        assert c.old.selector(a,155,6)==("SEQ_4",170)
        assert a[158:164]==c.callbacks.plain("BASE_ID_TERRITORY_TYPE",True,164,len(a)-3)
    check(4148333,2001711,140,45)
    assert u.native("EObj",{2001711})[2001711]["Column9"]==852117
    assert u.native("ArrayEventHandler",{852117})[852117]["Column1"]==131088
    warp=u.native("Warp",{131088})[131088]
    assert warp["Column1"]==212 and "砂之家" in warp["Column11"]
    goal,=[s for s in ref["steps"] if s["sequence"]==4 and s["interaction"]=="Interact"]
    assert [x.get("actor_id") for x in goal["remaining_consumers"] if x["field"]=="DataId"]==[2001711]
    assert any(x["field"]=="TargetTerritoryId" and x["value"]==212 for x in goal["remaining_consumers"])
    return dict(scene5Params=[65580,66850],stage3Candidate=6433744,marker=6445616,
                markerDistance=round(distance,4),stage4Zone=212,gateSlot=12,eobj=2001711,warp=131088,required="OPEN")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    result=extract()
    (HERE/"verified.json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    print(list(result["quests"]),result["trade"]["quantity"],result["trade"]["item"],
          len(result["cast"]["bound"]),len(result["cast"]["created"]),result["follow"]["markerDistance"],result["dispatch"])
