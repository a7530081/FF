"""Inspect compiled default-off plans in one independent service build."""
from pathlib import Path
from collections import Counter
import sys,re,hashlib,json
HERE=Path(__file__).resolve().parent
HAND=HERE.parent
WORK=HAND.parent
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,driver,read
BASE="87b2b60b"
def collect():
    short=b.module(HAND/"short-main")
    u=short.u
    rows=sum([read(HAND/"meeting-coverage"/(era+"-quest-status.json"))for era in ('hw','sb','shb','ew','dt')],[])
    a=b.module(HAND/"quest-reward-quality-audit")
    q={k:v[1] for k,v in a.proposals().items()}
    ids=[r["id"] for r in rows if r["status"]=="queued" and q[r["id"]]["questBattles"]]
    assert len(ids)==45
    offered={q[n]["questBattles"][0]["questBattleId"] for n in ids}
    qb=u.native("QuestBattle",offered)
    ic=u.native("InstanceContent",offered)
    cf=u.native("ContentFinderCondition",None)
    bindings={r["quest"]:r for r in read(HAND/"director-families/bindings.json")}
    plans=[];evidence={}
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(ids):
        (battle,)=k["questBattles"]
        content=battle["questBattleId"]
        assert content==tab["QUESTBATTLE0"] and not k["enabled"]
        (scene,pc),=[(int(name[-5:]),i) for name,r in ops.items() if name.startswith("OnScene")
                     for i,v in enumerate(r) if v[0]=="SELF" and v[3]=="YesNoQuestBattle"]
        r=ops[f"OnScene{scene:05d}"]
        assert r[pc+1][3]=="QUESTBATTLE0"
        call=next(i for i in range(pc+2,len(r)) if r[i][0]=="CALL")
        args=r[pc+2:call]
        assert all(x[0]=="LOADBOOL" for x in args)
        assert r[call]==("CALL",r[pc][1],3+len(args),2)
        dr=ops["IsAcceptDirectorResult"]
        assert (dr[2][3],dr[7][:3])==("GetQuestSequence",("EQ",0,6))
        stage=int(dr[6][3].removeprefix("SEQ_"))
        step,=[s for s in k["steps"] if s["seq"]==stage]
        assert [d["qty"]for d in step["todos"]]==[1]
        target=[a["enpcBaseId"] for a in step["targetEnpc"]]+[a["eobjId"] for a in step["targetEobj"]]
        assert len(target)==(0 if n==67180 else 1)
        if n==67180:
            assert stage==2 and tab["ACTOR2"]==5010000 and tab["EVENTRANGE1"]==5859634
            assert [t["QuestListenerParams[7]."+f] for f in ("Listener","ActorSpawnSeq","ConditionType","ConditionValue")]==[5010000,2,4,5859634]
            areaRow=u.native("Level",{5859634})[5859634]
            assert [areaRow[f] for f in ("EventId","Territory","Type","Radius")]==[67180,401,49,2]
            assert [i for i,e in u.native("Emote",None).items() if e["Column0"]=="張望"]==[22]
            assert "張望" in step["todos"][0]["text"]
            assert [ops["IsAcceptEvent"][i][3] for i in [80,84,91]]==["ACTOR2","GetQuestUI8AL","GetQuestBitFlag8"]
        area=tab["TERRITORYTYPE0"]
        if n in bindings:
            assert dr[9]==("VARARG",8,2,0) and dr[11][3]=="DIRECTOR_RESULT_ID_INSTANCE_CONTENT"
            assert dr[12]==("EQ",0,3,10) and dr[14][3]=="QUESTBATTLE0" and dr[15]==("EQ",0,8,10)
            assert content not in qb and ic[content]["Column0"]==7
            cfc=ic[content]["Column8"]
            assert bindings[n]==dict(quest=n,sequence=stage,content=content,cfc=cfc)
            assert [i for i,v in cf.items() if v["Column2"]==1 and v["Column3"]==content]==[cfc]
            assert cf[cfc]["Column45"]==7
            territory=cf[cfc]["Column1"]
            success=17
            family=dr[11][3]
        else:
            assert qb[content]["Quest"]==n and dr[10][3]=="DIRECTOR_RESULT_ID_QUEST_BATTLE_1"
            assert dr[11]==("EQ",0,3,9)
            cfc,=[i for i,v in cf.items() if v["Column2"]==5 and v["Column3"]==content]
            territory=cf[cfc]["Column1"];success=13;family=dr[10][3]
        assert dr[success][0]=="LOADBOOL" and dr[success][2]==1 and dr[success+1][0]=="RETURN"
        assert dr[success+2][0]=="LOADBOOL" and dr[success+2][2]==0 and dr[success+3][0]=="RETURN"
        assert all(v[2]==success+2 for v in dr[:success] if v[0]=="JMP")
        kind="solo-duty-entry" if n in bindings and step["type"] in ("talk","interact-eobj") else step["type"]
        plans.append(dict(Quest=n,Stage=stage,Next=min(s["seq"]for s in k["steps"] if s["seq"]>stage),
            Kind=kind,Target=target[0] if target else 0,Scene=scene,Family=family,
            Content=content,Cfc=cfc,Area=territory))
        evidence[n]=dict(originalKind=step["type"],source=digest,scenePC=pc,args=[x[2] for x in args],sequencePC=6,successPC=success,
            territories={x:v for x,v in tab.items() if x.startswith("TERRITORYTYPE")},areaConflict=territory!=area)
    assert len(plans)==45 and sum(p["Quest"] in bindings for p in plans)==29
    assert {n for n,r in evidence.items() if r["areaConflict"]}=={69311,69551,69602}
    tt=u.native("TerritoryType",{r["Area"] for r in plans})
    for p in plans:
        n=p["Quest"];stage=tt[p["Area"]]
        assert stage["Column10"]==p["Cfc"] and stage["Column0"]==cf[p["Cfc"]]["Column0"]
        if n in bindings:
            assert stage["Column9"]==29
        else:
            assert stage["Column9"]==9 and stage["Column23"]==p["Content"]
        key="TERRITORYTYPE1" if evidence[n]["areaConflict"] else "TERRITORYTYPE0"
        assert p["Area"]==evidence[n]["territories"][key]
        evidence[n].update(supportedAreaKey=key,territoryCode=stage["Column0"])
    return plans,evidence

def run():
    plans,evidence=collect()
    rows="\n".join("        "+str(p["Quest"])+"=>new("+",".join(json.dumps(v)for v in p.values())+")," for p in plans)
    sys.path.insert(0,str(WORK/"hw-base/67153-service"))
    import walking
    scope.BASE=scope.full.BASE=BASE
    patch=walking.write_patch(HERE/"battle-transition.patch","BattleTransition",(HERE/"BattleTransition.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        assert all(not book[p["Quest"]]["enabled"] for p in plans)
        for p in plans:
            row=book[p["Quest"]]
            step,=[s for s in row["steps"] if s["seq"]==p["Stage"]]
            assert step["type"]==p["Kind"],p
        assert sum(p["Kind"]=="solo-duty-entry" for p in plans)==27
        (tree/"battles.json").write_text(json.dumps(plans),encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["advanced"]==45 and result["special"]==1 and result["denied"]>=45*15,result
    record=dict(base=BASE,registered=False,live=False,synthetic=True,plans=plans,evidence=evidence,result=result,
        patches=[p.relative_to(WORK).as_posix()for p in stack],open=["67180-trigger","actor-activation","host-instance","victory","return","full-route","live"])
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
