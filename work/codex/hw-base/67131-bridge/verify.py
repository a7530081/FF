"""Replay an isolated 67131 receipt chain from active stage 1 through stage 255."""
from pathlib import Path
import argparse
import hashlib
import json
import sys

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
HW=HERE.parent
WORK=HW.parent
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import driver,scope,read

BASE="883b2545"

def sha(p):
    return hashlib.sha256(p.read_text(encoding="utf8").encode()).hexdigest()

def collect():
    prior=read(HW/"67131-look/verified.json")
    look=json.loads(json.dumps(b.module(HW/"67131-look").collect()))
    assert prior==dict(look,synthetic=True,result=dict(checks=204,denied=200,accepted=4))
    assert all(o["action"] is None for o in look["measured"]["points"])
    bt=read(HAND/"battle-transitions/verified.json")
    ret=read(HW/"battle-returns/verified.json")
    assert ret["patches"]==bt["patches"]+["hw-base/battle-returns/returns.patch"]
    assert sha(WORK/ret["patches"][-1])==ret["sha256"]
    plan,=[p for p in bt["plans"] if p["Quest"]==67131]
    assert plan==dict(Quest=67131,Stage=3,Next=4,Kind="talk",Target=1012366,Scene=6,
        Family="DIRECTOR_RESULT_ID_QUEST_BATTLE_1",Content=104,Cfc=395,Area=455)
    back,=[p for p in ret["plans"] if p["Quest"]==67131]
    assert back==dict(Quest=67131,Stage=4,Next=255,Slot=6,Area=401,Marker=10189383,Zero=False)
    short=b.module(HAND/"short-main")
    (n,t,q,_,_,ops,tab,_,digest),=short.sources([67131])
    assert digest==look["measured"]["scriptSha256"]
    assert dict(quest=67131,stage=4,basePc=50,sha256=digest) in ret["pc"]
    assert [(s["seq"],s["type"]) for s in q["steps"]]==[
        (0,"accept"),(1,"interact-eobj"),(2,"interact-eobj"),(3,"talk"),(4,"unresolved"),(255,"report")]
    target,=q["steps"][3]["targetEnpc"]
    assert (target["enpcBaseId"],target["levelRow"],target["territoryId"])==(1012366,5857993,401)
    assert q["steps"][4]["areaRows"][0]["rows"]==[10189383]
    lv=short.u.native("Level",{5857993,10189383})
    assert [[lv[x][a] for a in ("Object","Type","Territory")] for x in (5857993,10189383)]==[[1012366,8,401],[0,51,401]]
    assert [t[f"QuestListenerParams[{s}].{f}"] for s in (2,6) for f in ("Listener","ActorSpawnSeq")]==[1012366,3,5020000,4]
    assert [tab[k] for k in ("ACTOR1","QUESTBATTLE0","TERRITORYTYPE0","TERRITORYTYPE1")]==[1012366,104,455,401]
    accept=ops["IsAcceptEvent"]
    assert [accept[i][3] for i in (5,8,12,19,47,50)]==[
        "SEQ_3","ACTOR1","GetQuestUI8AL","GetQuestBitFlag8","SEQ_4","BASE_ID_TERRITORY_TYPE"]
    assert [accept[i] for i in (11,15,17,21,23)]==[("LOADK",7,1,0),("LE",0,7,8),("LOADBOOL",9,0,0),
        ("LOADK",12,1,0),("EQ",1,9,False)]
    assert [r[3] for r in ops["OnScene00006"][:2]]==["YesNoQuestBattle","QUESTBATTLE0"]
    director=ops["IsAcceptDirectorResult"]
    assert director[6][3]=="SEQ_3" and director[10][3]==plan["Family"] and director[13]==("LOADBOOL",9,1,0)
    qb=short.u.native("QuestBattle",{104})[104]
    assert qb["Quest"]==67131
    cfc=short.u.native("ContentFinderCondition",{395})[395]
    assert [cfc["Column1"],cfc["Column2"],cfc["Column3"]]==[455,5,104]
    assert short.u.native("TerritoryType",{455})[455]["Column10"]==395
    files=ret["patches"]+look["patches"]+["hw-base/67131-bridge/bridge.patch"]
    assert len(files)==len(set(files))
    return dict(base=BASE,quest=67131,registered=False,enabled=False,live=False,
        scriptSha256=digest,patches=files,sha256LF={f:sha(WORK/f) for f in files},
        probeSha256LF=sha(HERE/"Probe.cs"),stages=[1,2,3,4,255],points=look["measured"]["points"],
        talk=dict(slot=2,level=5857993,area=401,actor=1012366,AL=0,bit1=False),battle=plan,arrival=back,
        open=["acceptance","per-point-action","host-ledgers","interaction-distance","scene-dispatch",
              "actual-victory","actual-arrival","movie-794","persistence","settlement","live"])

def run():
    record=collect()
    scope.BASE=scope.full.BASE=BASE
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        for cls in ("CloudLookout67131","BattleTransition","SnowfieldReturn","CloudBridge67131"):
            assert (tree/"src/Reimagined.Runs"/(cls+".cs")).is_file(),cls
    result=driver.replay(HERE,BASE,[WORK/p for p in record["patches"]],setup,b.module(HAND/"contact-settlement").extra())
    assert result==dict(checks=408,denied=384,looks=8,wins=4,arrivals=4),result
    record.update(result=result,synthetic=True)
    (HERE/"verified.json").write_text(json.dumps(record,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)

if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    parser=argparse.ArgumentParser()
    parser.add_argument("--static",action="store_true")
    if parser.parse_args().static:print(json.dumps(collect(),ensure_ascii=False,indent=1))
    else:run()
