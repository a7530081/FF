"""67203/67204: static source checks and a single isolated two-quest replay."""
from pathlib import Path
import sys,hashlib,json,runpy
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
HAND=HERE.parents[1]/"expansion-handoff"
WORK=HAND.parent
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,driver,read
BASE="883b2545"


def collect():
    if not __debug__:raise RuntimeError("assertions required")
    count=runpy.run_path(str(HERE.parent/"67203-count/verify.py"))["collect"]()
    assert count["base"]==BASE and count["stages"]==[1,2,3]
    sky=read(HERE.parent/"67185-service/verified.json")
    assert sky["patches"][-1]=="hw-base/67185-service/sky.patch"
    assert sky["patches"][:-1]==count["patches"][:len(sky["patches"])-1]
    stack=count["patches"]+[sky["patches"][-1]]
    assert len(stack)==len(set(stack))
    short=b.module(HAND/"short-main")
    native=short.u.native
    levels=native("Level",{5918536,5867829,5867837,5868094,5854603})
    for row,kind,npc in [(5918536,8,1014850),(5867829,8,1012829),(5867837,8,1012827),
                         (5868094,8,1012834),(5854603,45,2005465)]:
        assert [levels[row][k] for k in ("Type","Object","Territory")]==[kind,npc,402]
    evidence=[]
    for n,t,q,line,ref,ops,tab,seqs,digest in short.sources([67203,67204]):
        a=n==67203
        assert line==(1668 if a else 1669)
        assert t["PreviousQuest[0]"]==n-1 and q["requirements"]["previous"]==[n-1] and q["requirements"]["previousJoin"]=="all"
        assert not q["enabled"] and t["ClassJobLevel[0]"]==q["level"]==59
        assert q["requirements"]["categoryId"]==t["ClassJobCategory0"]==142
        assert (t["IssuerStart"],t["IssuerLocation"],t["TargetEnd"])==(
            (1014850,5918536,1012834) if a else (1012834,5868094,2005465))
        assert t["GilReward"]==q["rewards"]["gil"]==(994 if a else 705)
        assert t["ExpFactor"]==q["rewards"]["expFactor"]==400
        assert not any(q["rewards"][k] for k in ("items","optionalItems","systemRewards"))
        assert [step["seq"] for step in q["steps"]]==([0,1,2,3,255] if a else [0,255])
        assert ops["OnScene00000"][3][3]=="QuestOffer" and ops["OnScene00001"][54 if a else 228][3]=="QuestAccepted"
        for slot,stage,actor in ([(0,1,1012829),(3,2,1012827),(12,3,1012827),(13,3,2005764),(14,255,1012834)]
                                if a else [(0,255,2005465)]):
            assert [t[f"QuestListenerParams[{slot}].{key}"] for key in ("Listener","ActorSpawnSeq")]==[actor,stage]
            assert [(r["listener_raw"],r["actor_spawn_seq"]) for r in ref["raw_listeners"] if r["slot"]==slot]==[(actor,stage)]
        if a:
            ev=ops["IsAcceptEvent"]
            for pc,symbol in [(8,"ACTOR1"),(157,"ACTOR4")]:
                assert ev[pc][3]==symbol and ev[pc+3:pc+20]==[
                    ("LOADK",7,1,0),("SELF",8,1,"GetQuestUI8AL"),("MOVE",10,5,0),("CALL",8,3,2),
                    ("LE",0,7,8),("JMP",0,pc+11,0),("LOADBOOL",9,0,0),("RETURN",9,2,0),
                    ("SELF",9,1,"GetQuestBitFlag8"),("MOVE",11,5,0),("LOADK",12,1,0),("CALL",9,4,2),
                    ("EQ",1,9,False),("JMP",0,pc+18,0),("LOADBOOL",9,0,1),("LOADBOOL",9,1,0),("RETURN",9,2,0)]
            assert ev[178][3]=="EOBJECT1" and tab["EOBJECT1"]==2005764
            assert ops["OnScene00003"][2][3]=="PlayCutScene" and tab[ops["OnScene00003"][3][3]]==894
            assert ops["OnScene00015"][:5]==[("SELF",3,0,"YesNoQuestBattle"),("GETTABLE",5,0,"QUESTBATTLE0"),
                ("CALL",3,3,2),("TEST",3,0,0),("JMP",0,11,0)]
            assert tab["QUESTBATTLE0"]==110 and tab["TERRITORYTYPE0"]==459
            qb=native("QuestBattle",{110})[110]
            assert [qb[k] for k in ("Quest","LevelSync","TimeLimit","QuestBattleScene")]==[67203,60,30,1]
            director=ops["IsAcceptDirectorResult"]
            assert [director[j][3]for j in (6,10)]==["SEQ_3","DIRECTOR_RESULT_ID_QUEST_BATTLE_1"]
            finish=ops["OnScene00017"]
            assert [finish[x][3]for x in (12,18,21,27)]==["TEXT_HEAVNA705_01667_GUIDANCESYSTEM_000_030",
                "TEXT_HEAVNA705_01667_GUIDANCESYSTEM_000_031","QuestReward","QuestCompleted"]
            assert finish[25:27]==[("TEST",3,0,0),("JMP",0,29,0)]
        else:
            assert "IsAcceptEvent" not in ops
            assert ops["OnScene00001"][0][3]=="CreateCharacter" and tab[ops["OnScene00001"][1][3]]==1012464
            assert ops["OnScene00002"][9][3]=="QuestReward" and ops["OnScene00003"][51][3]=="QuestCompleted"
            films=ops["OnScene00003"]
            assert [tab[films[j+1][3]] for j,x in enumerate(films) if x[0]=="SELF" and x[3]=="PlayCutScene"]==[897,898,899]
            assert tab["MOUNT0"]==50
        evidence.append(dict(quest=n,line=line,sha256=digest,gil=t["GilReward"]))
    return dict(sources=evidence,plans=stack,live=False,registered=False,enabled=False)


def run():
    evidence=collect()
    scope.BASE=scope.full.BASE=BASE
    sys.path.insert(0,str(WORK/"hw-base/67153-service"))
    import walking
    patch=walking.write_patch(HERE/"payment.patch","VanguardPayment67203",
        (HERE/"VanguardPayment67203.cs.in").read_text(encoding="utf8"))
    stack=[WORK/p for p in evidence["plans"]]+[patch]
    if sys.argv[1:]==["--static"]:
        print("PASS static",len(stack),evidence["sources"]);return
    assert not sys.argv[1:]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        quests={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for n in (67203,67204):
            assert not quests[n]["enabled"] and quests[n]["requirements"]["previous"]==[n-1]
            assert not quests[n]["rewards"]["systemRewards"]
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["paid"]==2 and result["gil"]==1699 and result["expiredRejected"] and result["denied"]>180,result
    record=dict(base=BASE,registered=False,enabled=False,live=False,synthetic=True,quests=[67203,67204],
        priorAssumed=[67202],result=result,sources=evidence["sources"],
        patches=[p.relative_to(WORK).as_posix()for p in stack],
        sha256LF={p.relative_to(WORK).as_posix():hashlib.sha256(p.read_text(encoding="utf8").encode()).hexdigest() for p in stack},
        open=["live dispatch","field enemy attribution","battle return","scene 2 to 3","mount entitlement","real client"])
    (HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
    print(result)


if __name__=="__main__":run()
