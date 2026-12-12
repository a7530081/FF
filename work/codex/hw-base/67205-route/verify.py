"""Static TC quest checks plus a synthetic replay of the optional observation patch."""
from dataclasses import replace
from hashlib import sha256
import gzip
import importlib.util
from itertools import permutations
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
HAND=HERE.parents[1]/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-return"))
import collect_pairs as prev

src=prev.src
Q=67205


def evidence():
    # Reuse only the verified duty identities and adjacent stages, not their live outcome.
    duty=[r for r in src.read(HAND/"duty-return/verified.json")["bindings"] if r["quest"]==Q]
    assert [(r["sequence"],r["cfc"],r["area"]["stage"],r["area"]["territory"]) for r in duty]==[
        (3,38,4,507),(5,90,6,433)]
    meta=src.read(HAND/"objective-args/sources.json")[str(Q)]
    file=(prev.branch.ARCHIVE/meta["raw"]).resolve()
    assert (prev.branch.ARCHIVE/"raw/luac").resolve() in file.parents
    raw=file.read_bytes()
    assert sha256(raw).hexdigest()==meta["sha256"] and all(r["sha256"]==meta["sha256"] for r in duty)
    with gzip.open(prev.branch.ROUTES,"rt",encoding="utf8") as f:
        ref=json.loads(next(text for i,text in enumerate(f,1) if i==1670))
    assert ref["quest_id"]==Q and meta["sha256"] in ref["callback_source_hashes"]
    assert ref["official_server_progression_verified"] is False
    route={r["sequence"]:r["remaining_consumers"][0] for r in ref["steps"]}
    assert [r["sequence"] for r in ref["steps"]]==[0,1,2,3,5,255]
    assert [route[s]["actor_id"] for s in (0,2,255)]==[1012848,1012850,1012857]
    assert route[5]["known_step_fields"]["DutyOptions"]=={"ContentFinderConditionId":90,"Enabled":False}
    quests=src.native("Quest",{Q,67692})
    t=quests[Q]
    table=src.params(t,"QuestParams",50,"ScriptArg")
    assert [t[k] for k in ("PreviousQuest[0]","ClassJobLevel[0]","ClassJobCategory0","IssuerStart","IssuerLocation",
                            "TargetEnd","GilReward")]==[67204,60,142,1012848,5867844,1012857,10000]
    assert [quests[67692][k] for k in ("PreviousQuest[0]","IssuerStart","IssuerLocation")]==[Q,1012857,5912493]
    assert [table[k] for k in ("ACTOR0","ACTOR1","ACTOR4","EOBJECT0","INSTANCEDUNGEON0","INSTANCEDUNGEON1")]==[
        1012848,1012850,1012857,2006358,38,20035]
    assert [t[f"TodoParams[{j}].ToDoCompleteSeq"] for j in range(7)]==[1,2,3,4,5,6,255]
    assert [t[f"TodoParams[{j}].ToDoLocation[0]"] for j in (0,1,6)]==[5872357,5867850,5912493]
    assert t["TodoParams[0].ToDoQty"]==6
    ids=[table[f"ENEMY{i}"] for i in range(6)]
    assert ids==[5872412,5872413,5872415,5872416,5872417,5872419]
    levels=src.native("Level",set(ids)|{5867844,5867850,5912493,5872357},{"Type","Object","Territory"})
    assert [levels[i] for i in (5867844,5867850,5912493,5872357)]==[
        dict(Type=8,Object=1012848,Territory=402),dict(Type=8,Object=1012850,Territory=402),
        dict(Type=8,Object=1012857,Territory=433),dict(Type=51,Object=0,Territory=402)]
    listeners={r["slot"]:r for r in ref["raw_listeners"]}
    def listener(j,seq,base,kind,value):
        cols=("ActorSpawnSeq","Listener","ConditionType","ConditionValue")
        rawkeys=("actor_spawn_seq","listener_raw","condition_type","condition_value")
        assert [t[f"QuestListenerParams[{j}].{col}"] for col in cols]==[seq,base,kind,value]
        assert [listeners[j][k] for k in rawkeys]==[seq,base,kind,value]
    listener(8,2,1012850,0,0)
    assert t["QuestListenerParams[8].ConditionBool"] is False
    assert t["QuestListenerParams[18].Listener"]==1012857 and t["QuestListenerParams[18].ActorSpawnSeq"]==255
    points=[]
    for i,(level,base) in enumerate(zip(ids,[5039,5039,4363,4397,4397,4398],strict=True)):
        listener(i+1,1,base,3,level)
        assert levels[level]==dict(Type=9,Object=base,Territory=402)
        points.append(dict(slot=i+1,base=base,level=level,pc=21+i*13))
    assert set(route[1]["enemy_ids"])=={p["base"] for p in points}

    fs={f.path:f for f in src.iter_protos(src.parse(raw))}
    funcs={}
    for fn in fs.values():
        ops=src.instructions(fn)
        for a,b in zip(ops,ops[1:]):
            if a[0]=="CLOSURE" and b[0]=="SETTABLE" and b[3]==a[1]:
                assert b[2] not in funcs
                funcs[b[2]]=fs[f"{fn.path}.{a[2]}"]
    seqs={r["Column0"]:r["Column1"] for r in src.native("QuestSystemDefine",set(range(25))).values()}
    assert seqs["SEQ_FINISH"]==255 and all(seqs[f"SEQ_{i}"]==i for i in range(1,7))
    paths={}
    for symbol,end in [("IsAcceptEvent",281),("IsAnnounce",246)]:
        ops=src.instructions(funcs[symbol])
        assert ops[:5]==prev.old.HEADER and ops[end:]==prev.old.FALSE_END
        pc=5
        chain=[]
        while pc<end:
            label,dest=prev.old.selector(ops,pc,6)
            assert label not in table
            chain.append([pc,seqs[label],dest])
            pc=dest
        assert [s for _,s,_ in chain]==[1,3,4,5,6,255] and pc==end
        paths[symbol]=chain
        assert ops[8:21]==[("GETTABLE",7,0,"ACTOR1"),("EQ",0,3,7),("JMP",0,21,0),
            ("SELF",7,1,"GetQuestBitFlag8"),("MOVE",9,5,0),("LOADK",10,1,0),("CALL",7,4,2),
            ("EQ",1,7,False),("JMP",0,18,0),("LOADBOOL",7,0,1),("LOADBOOL",7,1,0),("RETURN",7,2,0),("JMP",0,end,0)]
        assert ops[15][3] is False
        for i,p in enumerate(points):
            n=p["pc"]
            assert ops[n:n+13]==[("GETTABLE",7,0,f"ENEMY{i}"),("EQ",0,4,7),("JMP",0,n+13,0),
                ("LOADK",7,6,0),("SELF",8,1,"GetQuestUI8AL"),("MOVE",10,5,0),("CALL",8,3,2),
                ("LT",1,8,7),("JMP",0,n+10,0),("LOADBOOL",9,0,1),("LOADBOOL",9,1,0),("RETURN",9,2,0),("JMP",0,end,0)]
        assert ops[99:105]==prev.callbacks.plain("EOBJECT0",symbol=="IsAcceptEvent",end,end)
        x=chain[-1][0]+3
        assert ops[x:x+6]==prev.callbacks.plain("ACTOR4",True,x+6,end)
    check=prev.callbacks.instructions(funcs["IsTodoChecked"])
    assert check[12:16]==[("SELF",5,1,"GetQuestUI8AL"),("MOVE",7,3,0),("CALL",5,3,2),("LE",1,6,5)]
    def scene(n):return src.instructions(funcs[f"OnScene{n:05}"])
    assert scene(0)[3]==("SELF",3,0,"QuestOffer")
    assert scene(1)[48:50]==[("SELF",3,0,"QuestAccepted"),("CALL",3,2,1)]
    for n in range(2,9):
        assert scene(n)[0]==("SELF",3,0,"IsBattleNpcOwner") and scene(n)[6]==("SELF",3,0,"IsBattleNpcTriggerOwner")
    for n,pc,key in [(10,172,"INSTANCEDUNGEON0"),(13,16,"INSTANCEDUNGEON1")]:
        assert scene(n)[pc:pc+3]==[("SELF",3,0,"LogMessageContentOpen"),("GETTABLE",5,0,key),("CALL",3,3,1)]
    assert scene(19)[70:78]==[("SELF",4,0,"QuestReward"),("MOVE",6,2,0),("MOVE",7,1,0),("CALL",4,4,3),
                             ("TEST",4,0,0),("JMP",0,78,0),("SELF",6,0,"QuestCompleted"),("CALL",6,2,1)]
    return dict(quest=Q,name=t["Name"],raw=meta["raw"],sha256=meta["sha256"],r10Line=1670,
                points=points,paths=paths,sceneCalls=[[0,3],[1,48],[10,172],[13,16],[19,70],[19,76]],
                nextQuest=67692,registered=False,live=False,open=[2,"dispatch","kill credit","movement","reward"])


def export(data):
    out=[]
    for name,text in [("rule.py",(HERE/"rule.py").read_text(encoding="utf8")),
                      ("bindings.json",json.dumps({"points":data["points"]},separators=(",",":")))]:
        p="tools/quest-observation-67205/"+name
        lines=text.rstrip().splitlines()
        out.extend([f"diff --git a/{p} b/{p}","new file mode 100644","--- /dev/null","+++ b/"+p,
                    f"@@ -0,0 +1,{len(lines)} @@",*["+"+s for s in lines]])
    target=HERE/"route.patch"
    target.write_text("\n".join(out)+"\n",encoding="utf8",newline="\n")
    return target


def verify(rule,data):
    events=[rule.Defeat(1,23,Q,1,402,p["slot"],p["base"],p["level"],True,True) for p in data["points"]]
    counts=dict(orders=0,prefixes=0,duplicate=0,invalid=0,predicates=0,endpoints=0)
    credit=rule.verified_placements
    assert credit(1,23,events) is None
    for order in permutations(events):
        counts["orders"]+=1
        for n in range(7):
            assert credit(1,23,order[:n],enabled=True)==n
            counts["prefixes"]+=1
            if n:
                assert credit(1,23,order[:n]+(order[0],),enabled=True) is None
                counts["duplicate"]+=1
    for e in events:
        for field,val in [("owner",2),("attempt",24),("quest",67204),("stage",2),("slot",0),("territory",433),
                          ("level",5872357),("base",0),("owned",False),("defeated",False),("owner",True),("stage",True)]:
            assert credit(1,23,[replace(e,**{field:val})],enabled=True) is None
            counts["invalid"]+=1
        for al,expected in [(None,None),(True,None),(-1,None),(0,True),(5,True),(6,False),(255,False),(256,None)]:
            assert rule.event(Q,1,e.base,e.level,al=al,enabled=True) is expected
            counts["predicates"]+=1
    assert rule.event(Q,1,1012850,5867850,flag1=False,enabled=True) is True
    assert rule.event(Q,1,1012850,5867850,flag1=True,enabled=True) is False
    assert rule.event(Q,2,1012850,5867850,enabled=True) is False
    assert rule.event(Q,1,2006358,0,enabled=True) is True
    assert rule.event(Q,255,1012857,5912493,enabled=True) is True
    assert rule.event(Q,255,1012857,5912493) is None
    assert rule.event(Q,1,2006358,0,announce=True,enabled=True) is False
    counts["predicates"]+=7
    for case in [(Q,0,1012848,402,5867844,1),(Q,255,1012857,433,5912493,19)]:
        opts=dict(observed=True,accepted=True,completed=case[1]==255,enabled=True)
        assert rule.endpoint(*case,**opts) is True
        counts["endpoints"]+=1
        for idx in range(6):
            assert rule.endpoint(*case[:idx],case[idx]+1,*case[idx+1:],**opts) is not True
            counts["endpoints"]+=1
        for k,v in opts.items():
            assert rule.endpoint(*case,**{**opts,k:not v}) is not True
            counts["endpoints"]+=1
    return counts


def main():
    data=evidence()
    patch=export(data)
    with TemporaryDirectory(dir=HERE) as tmp:
        for args in (["--check"],[]):
            subprocess.run(["git","apply","--no-index",*args,str(patch)],check=True,cwd=tmp,
                           env=dict(os.environ,GIT_CEILING_DIRECTORIES=str(HERE)))
        spec=importlib.util.spec_from_file_location("observations",Path(tmp)/"tools/quest-observation-67205/rule.py")
        rule=importlib.util.module_from_spec(spec)
        sys.modules[spec.name]=rule
        spec.loader.exec_module(rule)
        data["synthetic"]=verify(rule,data)
    (HERE/"verified.json").write_text(json.dumps(data,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    print(data["synthetic"])


if __name__=="__main__":
    main()
