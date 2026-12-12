"""68068 resonance, separate area triggers and the 68069 offer. Static data, no service or game execution."""
import gzip
import struct
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
H=HERE.parents[1]/"expansion-handoff"
Q=68068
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


A,B=68068,68069
spec=importlib.util.spec_from_file_location("receivers",H/"duty-receivers/verify.py")
rc=importlib.util.module_from_spec(spec)
spec.loader.exec_module(rc)


from exdio import Exh,load_page,read_col


def extract():
    defs={q["questId"]:q for fp in sorted(HERE.parent.glob("*definitions*/*definitions.patch"))
          for q in links.added_json(fp)["quests"] if q["questId"] in (A,B)}
    tc=u.native("Quest",{A,B})
    seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
    assert seqs["SEQ_FINISH"]==255 and "SEQ_0" not in seqs
    meta=read(H/"objective-args/sources.json")
    with gzip.open(c.branch.ROUTES,"rt",encoding="utf8") as fd:
        refs={r["quest_id"]:(i,r) for i,s in enumerate(fd,1) if (r:=json.loads(s))["quest_id"] in tc}
    places={6794381,6853911,6853918,7008347,6854476,6854485,10162213,6853915,6854482,6866095,
            6853903,6853905,6853906,6853912,6853914,6854480,6794368,6853881,6854494,6846369,
            6794373,6904795,6992706,6992707}
    levels=u.native("Level",places,{"Object","Type","Territory","X","Y","Z"})
    def check(lid,obj,zone,kind=8):
        v=levels[lid]
        assert (v["Object"],v["Territory"],v["Type"])==(obj,zone,kind)
    tabs,ops,scripts,texts,out={},{},{},{},{}
    for q,prev,issuer,start,area,end,loc,slot,actor,gil,n,pc,reward in [
        (A,68067,1020827,6794381,612,1020592,6853915,24,"ACTOR7",4229,1,131,26),
        (B,A,1020589,6853911,612,1020596,6854494,19,"ACTOR12",802,1,137,22)]:
        t,d=tc[q],defs[q]
        assert not d["enabled"] and t["Expansion"]==2 and t["ClassJobLevel[0]"]==d["level"]==67
        assert t["ClassJobCategory0"]==d["requirements"]["categoryId"]==142 and t["PreviousQuestJoin"]==1
        assert [t[f"PreviousQuest[{i}]"] for i in range(3)]==[prev,0,0] and d["requirements"]["previous"]==[prev]
        assert (t["IssuerStart"],t["IssuerLocation"],t["TargetEnd"])==(issuer,start,end)
        assert d["rewards"]["gil"]==t["GilReward"]==gil and t["OtherReward"]==(0 if q==A else 2)
        assert links.targets(d["steps"][0])==[issuer] and links.targets(d["steps"][-1])==[end]
        check(start,issuer,area)
        check(loc,end,612)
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
        assert code["OnScene00000"][3:14]==[
            ("SELF",3,0,"QuestOffer"),("MOVE",5,2,0),("MOVE",6,1,0),("CALL",3,4,2),
            ("TEST",3,0,0),("JMP",0,12,0),("LOADK",3,1,0),("RETURN",3,2,0),("JMP",0,14,0),
            ("LOADK",3,0,0),("RETURN",3,2,0)]
        assert code[f"OnScene{n:05d}"][pc][3]=="QuestAccepted"
        ends={k:rc.endpoint(fs[k],seqs,tab,actor) for k in ("IsAcceptEvent","IsAnnounce")}
        assert all(r["stagePC"] is not None and r["needsZero"] for r in ends.values())
        _,paid=rc.script(raw)
        assert paid["scene"]==reward
        route=[]
        steps={x["seq"]:x for x in d["steps"]}
        direct=([(0,"ACTOR0",1020827,6794381,612,None,1),(1,"ACTOR4",1020589,6853911,612,3,5),
                 (2,"EOBJECT0",2008200,6853918,612,7,None),(4,"ACTOR8",1020593,6854476,683,12,15)] if q==A else
                [(0,"ACTOR0",1020589,6853911,612,None,1),(1,"ACTOR4",1020817,6794368,612,3,5),
                 (2,"ACTOR9",1020578,6853881,612,8,10),(3,"ACTOR9",1020578,6853881,612,13,15)])
        for s,key,npc,lid,zone,index,hint in direct:
            check(lid,npc,zone,45 if key=="EOBJECT0" else 8)
            assert tab[key]==npc and links.targets(steps[s])==[npc]
            if s:
                assert c.listener(t,ref,s,npc)["slot"]==index and t[f"TodoParams[{s-1}].ToDoLocation[0]"]==lid
                assert any(x["interaction"]=="Interact" and x["sequence"]==s and
                           x["remaining_consumers"][0].get("actor_id")==npc for x in ref["steps"])
            gates={k:post.branch(fs[k],s,key,seqs,tab) for k in ("IsAcceptEvent","IsAnnounce")}
            assert all(g["pc"] is not None for g in gates.values())
            route.append(dict(stage=s,key=key,base=npc,level=lid,zone=zone,slot=index,sceneHint=hint,callbacks=gates))
        if q==A:
            assert steps[2]["type"]=="interact-eobj" and steps[2]["targetEobj"][0]["levelRow"]==6853918
            for s in (3,5):
                assert steps[s]["type"]=="unresolved" and links.targets(steps[s])==[2008200]
                assert steps[s]["targetEobj"][0]["levelRow"] is None
            assert all(x["sequence"]!=3 for x in ref["steps"])
            _,pairs=c.director(raw,tab,seqs)
            assert pairs=={5:dict(pc=6,constant="INSTANCEDUNGEON0",content=20048)}
        choices=[(t[f"OptionalItemReward[{i}]"],t[f"OptionalItemCountReward[{i}]"],t[f"OptionalItemIsHQReward[{i}]"])
                 for i in range(len(d["rewards"]["optionalItems"]))]
        assert choices==[(x["itemId"],x["count"],x["hq"]) for x in d["rewards"]["optionalItems"]]
        out[q]=dict(name=d["name"],raw=src["raw"],sha256=src["sha256"],r10Line=line,previous=prev,level=67,
                    category=142,offerPC=3,acceptedPC=pc,route=route,receiver=end,receiverLevel=loc,slot=slot,
                    finish=ends,reward=paid,gil=gil,choices=choices)
    assert out[A]["choices"]==[(18559,1,True),(18560,1,True),(18561,1,True),(5673,3,False)]
    base={r[0]:r[1] for r in read(ARCH/"tables/ENpcResident.json")["rows"]}
    assert base[1020827]==base[1020589]=="伐折羅" and base[1020592]=="莉瑟"
    return dict(quests=out,bindings=cast(tc,tabs,ops,refs,check),transfers=transfers(tc[A],tabs[A],ops[A],refs[A][1],check),
                resonance=resonance(tc[A],tabs[A],ops[A],scripts[A],texts[A],refs[A][1],check,levels),
                menu=menu(ops[A],tabs[A],refs[A][1],texts[A]),cuts=cuts(ops[A],tabs[A]),
                nextScenes=following(ops[B],tabs[B],check),seqZero="OPEN",dispatch="OPEN",enabled=False)


def cast(tc,tabs,ops,refs,check):
    rows=[]
    for q,n,s,start,slots,pcs in [(A,1,0,1,[0,1,2],[0,4,8]),(A,5,1,4,[4,5,6],[0,4,8]),
                                 (B,1,0,1,[0,1,2],[0,4,8]),(B,5,1,4,[5,6,7,4],[3,7,11,15])]:
        body=ops[q][f"OnScene{n:05}"]
        assert [i for i,o in enumerate(body) if o[0]=="SELF" and o[3]=="BindCharacter"]==pcs
        for i,(pc,slot) in enumerate(zip(pcs,slots,strict=True),start):
            key=f"BIND_ACTOR_{i:02}"
            assert body[pc+1][3]==key
            level=tabs[q][key]
            npc=tc[q][f"QuestListenerParams[{slot}].Listener"]
            check(level,npc,612)
            assert c.listener(tc[q],refs[q][1],s,npc)["slot"]==slot
            rows.append(dict(quest=q,scene=n,stage=s,pc=pc,base=npc,level=level,slot=slot))
    for q in (A,B):
        assert not any(o[3] in ("CreateCharacter","CreateObject") for o in ops[q]["OnScene00001"])
    return rows


def transfers(t,tab,ops,ref,check):
    a,b=ops["IsAcceptEvent"],ops["IsAnnounce"]
    areas=[]
    for s,j,k,slot,zone,lid,pop,key,other in [(3,122,122,9,683,7008347,6854482,"TERRITORYTYPE0",146),
                                               (6,314,230,23,612,10162213,6866095,"TERRITORYTYPE1",364)]:
        check(lid,0,zone,51)
        check(pop,0,zone,40)
        assert t[f"TodoParams[{s-1}].ToDoLocation[0]"]==lid and c.listener(t,ref,s,5020000)["slot"]==slot
        assert tab[key]==zone and tab["POPRANGE"+key[-1]]==pop
        assert a[j-3][3]==b[k-3][3]==f"SEQ_{s}" and b[k:k+6]==c.callbacks.plain("BASE_ID_TERRITORY_TYPE",True,k+6 if s==3 else 262,262)
        assert a[j:j+23]==[
            ("GETTABLE",7,0,"BASE_ID_TERRITORY_TYPE"),("EQ",0,3,7),("JMP",0,other,0),
            ("GETTABLE",7,0,"OBJ_KIND_PC"),("EQ",0,2,7),("JMP",0,j+21,0),
            ("SELF",7,0,"GetCurrentTerritoryType"),("CALL",7,2,2),("GETTABLE",8,0,key),
            ("EQ",0,7,8),("JMP",0,364,0),("SELF",8,1,"GetQuestBitFlag8"),("MOVE",10,5,0),
            ("LOADK",11,1,0),("CALL",8,4,2),("EQ",1,8,False),("JMP",0,j+18,0),
            ("LOADBOOL",8,0,1),("LOADBOOL",8,1,0),("RETURN",8,2,0),("JMP",0,364,0),
            ("LOADBOOL",7,1,0),("RETURN",7,2,0)]
        assert a[j+15][3] is False
        areas.append(dict(stage=s,slot=slot,zone=zone,marker=lid,pop=pop,pc=j,nonPlayerTruePC=j+21,bit=1))
    entry,=[r for r in read(H/"duty-dawn-bindings/verified.json")["chains"] if r["quest"]==A]
    assert [entry[k] for k in ("stage","eobj","level","zone","guide","cfc","content","instanceZone")]==[
        5,2008201,6854480,683,1900689,263,20048,719]
    check(6854480,2008201,683,45)
    check(6854485,0,719,51)
    assert t["TodoParams[4].ToDoLocation[0]"]==6854485 and c.listener(t,ref,5,5010000)["slot"]==17
    assert u.native("EObj",{2008201})[2008201]["Column9"]==853507
    assert u.native("ArrayEventHandler",{853507})[853507]["Column0"]==1900689
    assert u.native("InstanceContentGuide",{1900689})[1900689]["Column0"]==20048
    assert c.terms.rows("ContentFinderCondition",["Content","ContentLinkType","TerritoryType"],{263})[263]==dict(
        Content=20048,ContentLinkType=1,TerritoryType=719)
    return dict(areas=areas,entry=entry)

def resonance(t,tab,ops,fs,text,ref,check,levels):
    key="quest/025/StmBda606_02532"
    h=Exh(key)
    token=bytes.fromhex("02280cff05454f626af6")+int(2008200).to_bytes(3,"big")+b"\x01\x03"
    found={}
    for pg,_ in h.pages:
        for i,_,_,_,row in load_page(key,pg)[3]:
            start=h.dsz+struct.unpack_from(">I",row,h.cols[1][1])[0]
            data=row[start:row.index(0,start)]
            if token in data:
                assert "共鳴" in text[read_col(h,row,0)]
                found[i]=data.index(token)
    assert found=={2:102,3:3,25:3,26:3}
    assert text["TEXT_STMBDA606_02532_TODO_01"]==text["TEXT_STMBDA606_02532_TODO_02"]
    assert "地下祭壇" in text["TEXT_STMBDA606_02532_SEQ_03"]
    args,checked=ops["GetTodoArgs"],ops["IsTodoChecked"]
    counters=[]
    for idx,j,k,field in [(1,19,21,"AL"),(2,27,32,"AH")]:
        assert t[f"TodoParams[{idx}].ToDoCompleteSeq"]==idx+1 and t[f"TodoParams[{idx}].ToDoQty"]==1
        getter="GetQuestUI8"+field
        assert args[j:j+7]==[("EQ",0,2,idx),("JMP",0,j+8,0),("SELF",5,1,getter),("MOVE",7,3,0),
                            ("CALL",5,3,2),("LOADK",6,0,0),("RETURN",5,3,0)]
        assert checked[k:k+10]==[("EQ",0,2,idx),("JMP",0,k+11,0),("SELF",5,1,getter),("MOVE",7,3,0),
            ("CALL",5,3,2),("LE",1,261,5),("JMP",0,k+8,0),("LOADBOOL",5,0,1),("LOADBOOL",5,1,0),("RETURN",5,2,0)]
        assert fs["IsTodoChecked"].consts[261-256]==1
        counters.append(dict(stage=idx+1,todo=idx,field=field,argsPC=j+2,checkedPC=k+2,threshold=1))
    a,b=ops["IsAcceptEvent"],ops["IsAnnounce"]
    retained=[]
    for s,slot,j,k in [(3,10,146,128),(4,16,230,182),(5,22,299,221)]:
        assert c.listener(t,ref,s,2008200)["slot"]==slot
        assert a[j:j+12]==[("GETTABLE",7,0,"EOBJECT0"),("EQ",0,3,7),("JMP",0,j+12 if s==3 else 364,0),
            ("SELF",7,1,"GetQuestUI8AL"),("MOVE",9,5,0),("CALL",7,3,2),("LT",1,7,260),
            ("JMP",0,j+9,0),("LOADBOOL",7,0,1),("LOADBOOL",7,1,0),("RETURN",7,2,0),("JMP",0,364,0)]
        assert fs["IsAcceptEvent"].consts[260-256]==1
        assert b[k:k+6]==c.callbacks.plain("EOBJECT0",False,k+6 if s==3 else 262,262)
        retained.append(dict(stage=s,slot=slot,pc=j,announcePC=k,announced=False,ui8alBelow=1))
    assert ops["OnScene00009"]==ops["OnScene00010"]==[("RETURN",0,1,0)]
    prompt=ops["OnScene00013"]
    assert prompt==ops["OnScene00019"]==ops["OnScene00024"]
    assert "地下祭壇" in text[prompt[1][3]]
    assert prompt[0]==("SELF",3,0,"YesNo") and prompt[3:]==[("GETTABLE",8,0,"DEFAULT_NO"),("CALL",3,6,2),
        ("TEST",3,0,0),("JMP",0,9,0),("RETURN",3,2,0),("JMP",0,11,0),("SELF",4,0,"CancelEventScene"),
        ("CALL",4,2,1),("RETURN",0,1,0)]
    assert tab["EVENTACTION0"]==19 and u.native("EventAction",{19})[19]["Column0"]=="共鳴"
    assert tab["INSTANCEDUNGEON1"]==20046
    assert not any(o[0]=="GETTABLE" and o[3] in ("EVENTACTION0","INSTANCEDUNGEON1") for a in ops.values() for o in a)
    objects=u.native("EObj",{2008200,2007972})
    assert [objects[k]["Column9"] for k in (2008200,2007972)]==[68068,2818140]
    names={r[0]:r[1] for r in read(ARCH/"tables/EObjName.json")["rows"]}
    assert names[2008200]=="賈萳乙太之光" and names[2007972]=="風脈泉"
    markers=[r[0] for r in read(ARCH/"tables/Level.json")["rows"] if r[6]==45 and r[7]==2008200]
    assert markers==[6853918]
    check(6846369,2007972,612,45)
    check(6794373,1020821,612)
    hint,=[x["remaining_consumers"][0]["known_step_fields"] for x in ref["steps"] if x["interaction"]=="AttuneAetherCurrent"]
    assert (hint["DataId"],hint["TerritoryId"],hint["AetherCurrentId"])==(2007972,612,2818140)
    assert all(abs(hint["Position"][k]-levels[6846369][k])<0.05 for k in "XYZ")
    assert any(x["sequence"]==1 and x["interaction"]=="AcceptQuest" and
               x["remaining_consumers"][0]["actor_id"]==1020821 for x in ref["steps"])
    assert not any(t[f"QuestListenerParams[{i}].Listener"] in (1020821,2007972) for i in range(64))
    return dict(textOffsets=found,counters=counters,retained=retained,action=19,emptyScenes=[9,10],
                repeatedPrompts=[13,19,24],textKey=prompt[1][3],cancelPC=9,wind=[6846369,2007972,2818140],
                otherActor=[6794373,1020821],actionResult="OPEN",firstWarpScene="OPEN")


def menu(ops,tab,ref,text):
    a=ops["OnScene00015"]
    assert a[28]==("SELF",3,0,"Menu") and a[33]==("CALL",3,6,2)
    keys=[a[i][3] for i in range(29,33)]
    assert all(k in text for k in keys) and len(set(keys))==4
    assert [(i,o) for i,o in enumerate(a) if o[0] in ("EQ","JMP")]==[
        (49,("EQ",0,3,1)),(50,("JMP",0,66,0)),(65,("JMP",0,97,0)),(66,("EQ",0,3,2)),
        (67,("JMP",0,83,0)),(82,("JMP",0,97,0))]
    assert a[119][3]=="ScreenImage" and tab[a[120][3]]==502
    assert a[125][3]=="LogMessageContentOpen" and tab[a[126][3]]==20048
    hint,=[z["value"] for x in ref["steps"] if x["sequence"]==4 for z in x["remaining_consumers"] if z["field"]=="DialogueChoices"]
    assert hint==[dict(Answer=keys[1],Prompt=keys[0],Type="List")]
    return dict(scene=15,pc=28,keys=keys,mergePC=97,image=502,content=20048,requiredAnswer="OPEN")


def cuts(ops,tab):
    bg=c.terms.rows("TerritoryType",["Bg"],{683,719})
    out=[]
    for n,pc,k,z in [(12,5,1465,683),(25,5,1466,719),(25,11,1467,None)]:
        body=ops[f"OnScene{n:05}"]
        assert body[pc]==("SELF",3,0,"PlayCutScene") and tab[body[pc+1][3]]==k
        assert body[pc+2]==("CALL",3,3,1)
        cut=read(u.ROOT/f"data/story/cutscenes/{k}.json")
        assert cut["playedByQuests"]==[A] and cut["cutb"]=="cut/"+u.native("Cutscene",{k})[k]["Column0"]+".cutb"
        path=(ARCH/cut["raw"]).resolve()
        assert (ARCH/"raw/cutb").resolve() in path.parents
        raw=path.read_bytes()
        backdrop=bg[z]["Bg"] if z else "ex1/05_zon_z2/evt/z2e3/level/z2e3"
        assert len(raw)==cut["bytes"] and cut["level"]==[backdrop] and backdrop.encode() in raw
        out.append(dict(scene=n,pc=pc,cut=k,background=backdrop,match=z,sha256=sha256(raw).hexdigest()))
    return out


def following(code,tab,check):
    created=[]
    for n,expected in [(10,[1011887,1019541,1018509,1015903,1019082]),(16,[1011887,1019541,1018509,1021985,1021986,1022004])]:
        a=code[f"OnScene{n:05}"]
        actors=[tab[a[i+1][3]] for i,o in enumerate(a) if o[0]=="SELF" and o[3]=="CreateCharacter"]
        assert actors==expected
        created.append(dict(scene=n,actors=actors))
    a=code["OnScene00016"]
    assert a[9][3]=="CreateObject" and tab[a[10][3]]==2008208 and tab[a[11][3]]==6992706
    assert a[1284][3]=="Menu" and a[1289]==("CALL",11,6,2)
    check(6992706,0,612,5)
    check(6992707,0,612,5)
    check(6904795,0,612,40)
    return dict(created=created,actor=1020578,stages=[2,3],slots=[8,13],object=2008208,menuPC=1284)


if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    result=extract()
    (HERE/"verified.json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    print(list(result["quests"]),[r["field"] for r in result["resonance"]["counters"]],
          [r["zone"] for r in result["transfers"]["areas"]],len(result["bindings"]),result["dispatch"])
