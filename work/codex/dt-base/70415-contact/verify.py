"""70415 contact evidence. Static data, no service or game execution."""
import gzip
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
H=HERE.parents[1]/"expansion-handoff"
Q=70415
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


def extract():
    book=links.added_json(HERE.parent/"definitions/definitions.patch")["quests"]
    q,=[e for e in book if e["questId"]==Q]
    assert q["nativeId"]=="KinGma120_04879" and not q["enabled"]
    steps={s["seq"]:s for s in q["steps"]}
    tc=u.native("Quest",{Q})[Q]
    tab=u.params(tc,"QuestParams",50,"ScriptArg")
    seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
    assert "SEQ_0" not in seqs and "SEQ_0" not in tab and seqs["SEQ_5"]==5
    meta=read(H/"objective-args/sources.json")[str(Q)]
    path=(ARCH/meta["raw"]).resolve()
    assert (ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
    raw=path.read_bytes()
    old,=[x for x in read(H/"duty-post-talk/verified.json")["rows"] if x["quest"]==Q]
    with gzip.open(c.branch.ROUTES,"rt",encoding="utf8") as source:
        line,ref=next((i,r) for i,s in enumerate(source,1) if (r:=json.loads(s))["quest_id"]==Q)
    assert sha256(raw).hexdigest()==meta["sha256"]==old["sha256"] in ref["callback_source_hashes"]
    assert ref["official_server_progression_verified"] is False
    assert (old["stage"],old["previousArea"],old["npc"],old["scene"]["number"],old["scene"]["serverSelection"])==(5,1188,1046790,22,"OPEN")
    reg=registered(raw)
    ops={k:c.callbacks.instructions(f) for k,f in reg.items()}
    checks={}
    for callback,key,end in (("IsAcceptEvent","accept",271),("IsAnnounce","announce",247)):
        a=ops[callback]
        assert post.branch(reg[callback],5,"ACTOR15",seqs,tab)==old[key]
        assert old[key]["pc"] is None and "ACTOR15" not in reg[callback].consts
        pc=5
        route=[]
        while pc<end:
            symbol,nxt=c.old.selector(a,pc,6)
            assert seqs[symbol]==tab.get(symbol,seqs[symbol])!=5 and pc<nxt<=end
            route.append([pc,symbol,seqs[symbol]])
            pc=nxt
        assert pc==end and a[pc:]==c.old.FALSE_END and [r[2] for r in route]==[1,2,3,4,6,255]
        # A call with quest sequence 5 falls through the entire selector chain.
        sixth=post.branch(reg[callback],6,"ACTOR16",seqs,tab)
        after=sixth["actorPC"]+21
        assert c.old.selector(a,after,3)==("ACTOR17",after+6)
        assert a[after+3:after+5]==[("LOADBOOL",7,int(key=="accept"),0),("RETURN",7,2,0)]
        checks[callback]=dict(stage5MissPath=route,falsePC=pc,ifCalledAt5=False,
                              stage6Target=sixth,stage6OtherPC=after,otherResult=(key=="accept"))
    # Do not interpret the work layout or the generic gimmick check as completion.
    assert sorted(k for k,f in reg.items() if "SEQ_5" in f.consts)==["GetGimmickState","_GetFreeWorkInfo"]
    assert ops["_GetFreeWorkInfo"][31:34]==[("LOADK",2,1,0),("LOADK",3,4,0),("RETURN",2,3,0)]
    assert ops["GetGimmickState"][28]==("JMP",0,36,0) and ops["GetGimmickState"][36][3]=="IsBattleNpcTriggerOwner"
    args=ops["GetTodoArgs"]
    checked=ops["IsTodoChecked"]
    for a,first,stride in [(args,11,8),(checked,10,11)]:
        assert a[5:8]==[("GETTABLE",5,0,"SEQ_0"),("EQ",0,4,5),("JMP",0,first,0)]
        for i in range(5):
            start=first+i*stride
            assert a[start:start+2]==[("EQ",0,2,i),("JMP",0,start+stride,0)]
        assert a[start+2:start+5]==[("SELF",5,1,"GetQuestUI8AL"),("MOVE",7,3,0),("CALL",5,3,2)]
    assert args[48:50]==[("LOADK",6,0,0),("RETURN",5,3,0)]
    assert checked[59:64]==[("LE",1,1,5),("JMP",0,62,0),("LOADBOOL",5,0,1),("LOADBOOL",5,1,0),("RETURN",5,2,0)]
    def listener(i,field):
        return tc[f"QuestListenerParams[{i}].{field}"]
    assert [i for i in range(64) if f"QuestListenerParams[{i}].ActorSpawnSeq" in tc and listener(i,"ActorSpawnSeq")==5]==[20]
    assert all(listener(20,f) is False for f in ("ConditionBool","VisibleBool","AcceptBool","AnnounceBool"))
    assert listener(20,"ActorDespawnSeq")==4
    assert all(listener(i,f) is True for i in (19,21,22,26) for f in ("ConditionBool","VisibleBool"))
    names={r[0]:r[1] for r in read(ARCH/"tables/ENpcResident.json")["rows"]}
    homonyms={k:v for k,v in tab.items() if names.get(v)==names[1046790]}
    assert set(homonyms)=={"ACTOR0","ACTOR2","ACTOR5","ACTOR14","ACTOR15","ACTOR17","ACTOR21","LOC_ACTOR1"}
    placements={k:[] for k in homonyms}
    for row in read(ARCH/"tables/Level.json")["rows"]:
        for k,v in homonyms.items():
            if row[7]==v and row[6]==8:
                placements[k].append([row[0],row[10]])
    assert {k:arr for k,arr in placements.items() if any(zone==1188 for _,zone in arr)}=={
        "ACTOR15":[[10756728,1188]],"ACTOR17":[[10314692,1188]],"ACTOR21":[[10314696,1188]]}
    ids={10756728,10314701,*range(10314691,10314701)}
    levels=u.native("Level",ids,{"Object","Type","Territory","X","Y","Z"})
    assert tc["TodoParams[3].ToDoLocation[0]"]==10314701 and levels[10314701]["Type"]==51
    assert all(v["Territory"]==1188 for v in levels.values())
    for i in range(10):
        row=levels[10314691+i]
        assert row["Type"]==8 and row["Object"]==tab[f"ACTOR{16+i}"]==1046776+i
    assert levels[10756728]["Object"]==1046790 and levels[10756728]["Type"]==8
    actors=[(5,20,15,1046790,10756728),(6,21,16,1046776,10314691),
            (6,22,17,1046777,10314692),(255,26,21,1046781,10314696)]
    bases=u.native("ENpcBase",{x[3] for x in actors})
    contact=[]
    for stage,slot,key,npc,lid in actors:
        assert tab[f"ACTOR{key}"]==listener(slot,"Listener")==npc and listener(slot,"ActorSpawnSeq")==stage
        cols=[k for k,v in bases[npc].items() if v==Q]
        assert cols==["Column3" if stage==255 else "Column2"]
        if slot!=22:
            idx={5:4,6:5,255:6}[stage]
            t=f"TodoParams[{idx}]."
            assert tc[t+"ToDoCompleteSeq"]==stage and tc[t+"ToDoQty"]==1 and tc[t+"ToDoLocation[0]"]==lid
            assert all(tc[t+f"ToDoLocation[{i}]"]==0 for i in range(1,8))
            assert links.targets(steps[stage])==[npc] and steps[stage]["targetEnpc"][0]["levelRow"]==lid
            r,=[r for r in ref["steps"] if r["sequence"]==stage]
            assert [x["actor_id"] for x in r["remaining_consumers"]]==[npc]
            if stage==5:
                needs=r["remaining_consumers"][0]["needs"]
                assert "actual scene number" in needs and "successful scene return contract" in needs
        contact.append(dict(stage=stage,slot=slot,base=npc,level=lid,actor=key,questColumn=cols[0],
                            isObjective=slot!=22,condition=listener(slot,"ConditionBool"),visible=listener(slot,"VisibleBool")))
    _,trace=links.functions(q,meta)
    texts={i:(k,t) for i,k,t in read(ARCH/trace["textTable"])["rows"]}
    assert steps[5]["journalText"]==texts[5][1] and "生息碼頭" in texts[5][1]
    assert steps[6]["journalText"]==texts[6][1] and "朋友的燈火" in texts[6][1]
    assert names[1046790] in texts[28][1] and names[1046776] in texts[29][1]
    scenes={int(k[7:]):a for k,a in ops.items() if k.startswith("OnScene")}
    assert sorted(scenes)==list(range(34))
    byName=sorted(n for n in scenes if any("WUKLAMAT" in str(v) for v in reg[f"OnScene{n:05d}"].consts))
    assert byName==[1,3,4,7,17,22,25,29]
    walks=[n for n in byName if any(t[0]=="SELF" and t[2:4]==(2,"WalkOut") for t in scenes[n])]
    assert walks==[1,22] and scenes[1][43][3]=="QuestAccepted"
    a=scenes[22]
    assert [i for i,t in enumerate(a) if t[0]=="SELF" and t[3]=="Talk"]==[9,15,27]
    assert not any(t[0]=="SELF" and t[3] in ("BindCharacter","QuestAccepted","QuestCompleted","QuestReward") for t in a)
    for pc,j in zip((9,15,27),(166,167,168)):
        assert a[pc]==("SELF",3,2,"Talk") and a[pc+3]==("GETTABLE",7,0,texts[j][0])
        assert a[pc+5]==("CALL",3,6,1)
    assert "父親" in texts[166][1] and "父親" in texts[6][1]
    assert names[1046776] in texts[168][1] and "北邊" in texts[168][1]
    assert [a[i][2:4] for i in (47,55,59)]==[(2,"WalkOut"),(2,"Transparency"),(2,"WaitForTransparency")]
    assert a[56][3]=="TRANS_TYPE_FADE_OUT" and a[-1]==("RETURN",0,1,0)
    assert [n for n in byName if any(t[0]=="GETTABLE" and t[3]==texts[168][0] for t in scenes[n])]==[22]
    assert scenes[25][12][3]==texts[169][0] and scenes[29][63][3]=="QuestReward" and scenes[29][69][3]=="QuestCompleted"
    converted=read(u.ROOT/f"data/story/scenes/{Q}.json")
    exported,=[s["steps"] for s in converted["scenes"] if s["scene"]==22]
    assert [(x["actor"],x["textKey"],x["text"]) for x in exported if x.get("method")=="Talk"]==[
        ("target",*texts[j]) for j in (166,167,168)]
    binds={}
    for n,base,lid in [(23,286,10314692),(29,291,10314697)]:
        binds[n]=[]
        for i in range(4):
            symbol=f"BIND_ACTOR_{base+i:05d}"
            assert scenes[n][i*3:i*3+3]==[("SELF",3+i,0,"BindCharacter"),("GETTABLE",5+i,0,symbol),("CALL",3+i,3,2)]
            assert tab[symbol]==lid+i
            binds[n].append(dict(symbol=symbol,level=lid+i,base=levels[lid+i]["Object"],register=3+i))
    assert [scenes[23][j][2:4] for j in (45,51,78)]==[(2,"Talk"),(2,"Talk"),(6,"Talk")]
    assert binds[23][0]["base"]==1046777 and binds[23][-1]["base"]==1046780
    delta={k:round(levels[10314691][k]-levels[10756728][k],3) for k in ("X","Y","Z")}
    assert delta["Z"]<0 and delta["X"]<0
    return dict(quest=Q,native=q["nativeId"],raw=meta["raw"],sha256=meta["sha256"],textTable=trace["textTable"],
                r10Line=line,r10Missing=needs,territory=1188,contact=contact,
                homonyms={k:dict(base=v,levelZone=placements[k]) for k,v in homonyms.items()},
                callbacks=checks,todo=dict(index=4,requiresSeqNotZeroSymbol=True,argsPC=43,checkedPC=54,
                                          args=["UI8AL",0],checked="UI8AL >= 1",seqZeroValue="OPEN"),
                scenes=dict(sameSpeakerSymbol=byName,targetWalkOut=walks,accepted=1,candidate=22,
                            candidateTextRows=[166,167,168],talkPC=[9,15,27],walkPC=47,fadePC=55,nextDelta=delta,
                            binds=binds,otherTextRow=169,reward=29),
                listenerDispatch="OPEN",sceneSelection="OPEN",advance="OPEN",enabled=False)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    result=extract()
    (HERE/"verified.json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    print(Q,len(result["homonyms"]),result["scenes"]["targetWalkOut"],result["scenes"]["nextDelta"],
          [x["falsePC"] for x in result["callbacks"].values()],result["advance"])
