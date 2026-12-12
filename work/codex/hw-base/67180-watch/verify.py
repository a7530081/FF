"""Inspect compiled default-off plans in one independent service build."""
from pathlib import Path
from collections import Counter
import sys,re,hashlib,json
HERE=Path(__file__).resolve().parent
HAND=HERE.parents[1]/"expansion-handoff"
WORK=HAND.parent
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,driver,read
BASE="883b2545"

def collect():
    if not __debug__:raise RuntimeError('assertions required')
    short=b.module(HAND/"short-main")
    native=short.u.native
    n,t,q,line,ref,ops,tab,seqs,sha=next(short.sources([67180]))
    assert n==67180 and not q["enabled"] and q["requirements"]["previous"]==[67179]
    assert t["PreviousQuest[0]"]==67179 and t["ClassJobLevel[0]"]==q["level"]==57
    assert t["ClassJobCategory0"]==q["requirements"]["categoryId"]==142
    assert t["GilReward"]==q["rewards"]["gil"]==595 and t["ExpFactor"]==q["rewards"]["expFactor"]==400
    assert not any(q["rewards"][k]for k in ("items","optionalItems","systemRewards"))
    assert [(s["seq"],s["type"])for s in q["steps"]]==[(0,"accept"),(1,"unresolved"),(2,"unresolved"),(255,"report")]
    assert [t["IssuerStart"],t["IssuerLocation"],t["TargetEnd"]]==[1013085,5858428,1013089]
    assert [tab[k]for k in ["ACTOR0","ACTOR2","ACTOR4","EVENTRANGE0","EVENTRANGE1","QUESTBATTLE0","TERRITORYTYPE0"]]==[
        1013085,5010000,1013089,5859631,5859634,107,461]
    assert [i for i,e in native("Emote",None).items() if e["Column0"]=="張望"]==[22]
    levels=native("Level",{5858428,5858838,5859631,5859634,5859635,5859638})
    for row,actor in [(5858428,1013085),(5858838,1013089)]:
        assert [levels[row][key] for key in ("Type","Object","Territory")]==[8,actor,401]
    slots={x["slot"]:x for x in ref["raw_listeners"]}
    assert slots[12]["actor_spawn_seq"]==t["QuestListenerParams[12].ActorSpawnSeq"]==255
    assert slots[12]["listener_raw"]==t["QuestListenerParams[12].Listener"]==1013089
    ev=ops["IsAcceptEvent"]
    for pc,actor in [(8,"ACTOR0"),(38,"ACTOR2"),(80,"ACTOR2")]:
        assert ev[pc][3]==actor and ev[pc+3:pc+20]==[
            ("LOADK",7,1,0),("SELF",8,1,"GetQuestUI8AL"),("MOVE",10,5,0),("CALL",8,3,2),
            ("LE",0,7,8),("JMP",0,pc+11,0),("LOADBOOL",9,0,0),("RETURN",9,2,0),
            ("SELF",9,1,"GetQuestBitFlag8"),("MOVE",11,5,0),("LOADK",12,1,0),("CALL",9,4,2),
            ("EQ",1,9,False),("JMP",0,pc+18,0),("LOADBOOL",9,0,1),("LOADBOOL",9,1,0),("RETURN",9,2,0)]
    assert ev[128][3]=="ACTOR4" and ev[131:133]==[("LOADBOOL",7,1,0),("RETURN",7,2,0)]
    ranges=[]
    for stage,slot,row,marker,radius in [(1,2,5859631,5859635,2.3),(2,7,5859634,5859638,2.0)]:
        step=q["steps"][stage]
        assert not step["targetEnpc"] and not step["targetEobj"] and step["areaRows"][0]["rows"]==[marker]
        assert step["todos"][0]["qty"]==1 and "張望" in step["todos"][0]["text"]
        assert levels[marker]["Type"]==51 and levels[marker]["Territory"]==401
        assert [levels[row][k]for k in ("Type","Object","Territory","EventId")]==[49,5000000,401,67180]
        assert abs(levels[row]["Radius"]-radius)<.00001
        assert [t[f"QuestListenerParams[{slot}].{k}"]for k in ("Listener","ActorSpawnSeq","ConditionType","ConditionValue")]==[5010000,stage,4,row]
        assert [t[f"QuestListenerParams[{slot-1}].{k}"]for k in ("Listener","ActorSpawnSeq","ConditionValue")]==[5010000,stage,0]
        assert (slots[slot]["listener_raw"],slots[slot]["actor_spawn_seq"])==(5010000,stage)
        ranges.append(dict(stage=stage,slot=slot,level=row,radius=radius,markerOnly=marker))
    qb=native("QuestBattle",{107})[107]
    assert [qb[k]for k in ("Quest","LevelSync","TimeLimit","QuestBattleScene")]==[67180,59,30,1]
    dr=ops["IsAcceptDirectorResult"]
    assert (dr[6][3],dr[10][3])==("SEQ_2","DIRECTOR_RESULT_ID_QUEST_BATTLE_1")
    assert [ops[f"OnScene{s:05d}"][pc][3]for s,pc in [(0,7),(1,48),(4,0),(4,1),(10,0),(10,1),(17,22),(17,28)]]==[
       "QuestOffer","QuestAccepted","SystemTalk","TEXT_HEAVNA503_01644_SYSTEM_000_010",
       "YesNoQuestBattle","QUESTBATTLE0","QuestReward","QuestCompleted"]
    assert ops["OnScene00010"][3:5]==[("TEST",3,0,0),("JMP",0,11,0)]
    assert ops["OnScene00017"][26:28]==[("TEST",3,0,0),("JMP",0,30,0)]
    plan,=[x for x in read(HAND/"battle-transitions/verified.json")["plans"] if x["Quest"]==67180]
    assert [plan[k]for k in ("Stage","Next","Content","Cfc","Area","Scene")]==[2,255,107,401,461,10]
    assert short.q[67181]["requirements"]["previous"]==[67180] and short.q[67181]["issuer"]["enpcBaseId"]==1013089
    return dict(ranges=ranges,line=line,sha256=sha,conditionalScenes=[0,1,4,10,17],successor=67181)

def run():
    evidence=collect()
    scope.BASE=scope.full.BASE=BASE
    sys.path.insert(0,str(WORK/"hw-base/67153-service"))
    import walking
    patch=walking.write_patch(HERE/"watch.patch","CloudWatch67180",(HERE/"CloudWatch67180.cs.in").read_text(encoding="utf8"))
    stack=[WORK/p for p in read(WORK/"hw-base/battle-returns/verified.json")["patches"]]+[patch]
    scope.BASE=scope.full.BASE=BASE
    if sys.argv[1:]==["--static"]:
        print("PASS static",evidence);return
    assert not sys.argv[1:]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        row,=[x for x in read(tree/driver.BOOK/"complete.json")["quests"] if x["questId"]==67180]
        assert not row["enabled"] and row["requirements"]["categoryId"]==142
        assert row["issuer"]["levelRow"]==5858428 and row["receiver"]["levelRow"]==5858838
        assert not row["rewards"]["systemRewards"]
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["paid"]==1 and result["denied"]>80,result
    record=dict(base=BASE,registered=False,live=False,synthetic=True,quest=67180,result=result,evidence=evidence,
        patches=[p.relative_to(WORK).as_posix()for p in stack],sha256=hashlib.sha256(patch.read_bytes().replace(b"\r\n",b"\n")).hexdigest())
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
