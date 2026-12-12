"""Verify 67203 field evidence and replay an isolated, default-off projection."""
from pathlib import Path
import argparse
import hashlib
import json
import runpy
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
FIELD=HERE.parent/"67203-field"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,driver,read
BASE="883b2545"

def collect():
    field=read(FIELD/"evidence.json")
    assert field==runpy.run_path(str(FIELD/"evidence.py"))["collect"]()
    assert field["thresholds"]==[1,7,1] and field["marker"]==5934974
    assert [(r["stage"],r["slot"],r["actor"],r["level"]) for r in field["actors"]]==[
        (1,0,1012829,5867829),(2,3,1012827,5867837),(2,11,2006357,5932938),(3,12,1012827,5867837)]
    pairs=[(4391,5867945),(4392,5867947),(4393,5867948),(4393,5867949),
           (4394,5867950),(4395,5867951),(4396,5867952)]
    assert field["enemies"]==[dict(level=l,base=a,slot=4+i,area=402,pc=57+13*i) for i,(a,l) in enumerate(pairs)]
    battle=read(HAND/"battle-transitions/verified.json")
    assert field["callbackSha256"]==battle["evidence"]["67203"]["source"]
    plan,=[p for p in battle["plans"] if p["Quest"]==67203]
    assert (plan["Stage"],plan["Target"],plan["Scene"],plan["Content"],plan["Cfc"],plan["Area"])==(3,1012827,15,110,399,459)
    short=b.module(HAND/"short-main")
    (n,t,q,_,_,ops,tab,_,digest),=short.sources([67203])
    assert digest==field["callbackSha256"]
    assert [(x["seq"],x["type"]) for x in q["steps"]]==[
        (0,"accept"),(1,"unresolved"),(2,"unresolved"),(3,"unresolved"),(255,"report")]
    for s in q["steps"][1:4]:
        assert not s["kills"] and not s["targetEobj"]
        assert [a["enpcBaseId"] for a in s["targetEnpc"]]==[1012829 if s["seq"]==1 else 1012827]
    assert q["steps"][2]["targetEnpc"][0]["levelRow"] is None
    a=ops["OnScene00006"]
    assert [a[i][3] for i in (0,6,13,14)]==["IsBattleNpcOwner","IsBattleNpcTriggerOwner","LogMessage","EVENT_NOT_TALK"]
    assert a[5]==("JMP",0,13,0) and a[12]==("JMP",0,17,0)
    accept=ops["IsAcceptEvent"]
    assert [accept[i][3] for i in (44,47,157,161,168)]==["ACTOR4","GetQuestBitFlag8","ACTOR4","GetQuestUI8AL","GetQuestBitFlag8"]
    assert all(v[3]!="GetQuestUI8AL" for v in accept[44:57])
    source=(HERE/"count.patch").read_text(encoding="utf8")
    assert all(f"({base},{level})" in source for base,level in pairs)
    assert source.count("bool enabled=false")==2
    patches=battle["patches"]+["hw-base/67203-count/count.patch"]
    return dict(base=BASE,quest=67203,registered=False,enabled=False,live=False,stages=[1,2,3],
        patches=patches,sha256LF={p:hashlib.sha256((WORK/p).read_text(encoding="utf8").encode()).hexdigest() for p in patches},
        field=field,subsequentBattle=plan,open=["native-order","kills-versus-script","live-owner",
        "spawn","stage-transition","counter-writes","persistence","quest-battle","payment","live"])

def run():
    report=collect()
    scope.BASE=scope.full.BASE=BASE
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        row,=[q for q in read(tree/driver.BOOK/"complete.json")["quests"] if q["questId"]==67203]
        assert not row["enabled"] and row["steps"][2]["todos"][0]["qty"]==7
    result=driver.replay(HERE,BASE,[WORK/p for p in report["patches"]],setup,b.module(HAND/"contact-settlement").extra())
    assert result==dict(checks=403505,denied=301,paths=40320,kills=282240,contacts=40320,positions=[5040]*8),result
    report.update(result=result,synthetic=True)
    (HERE/"verified.json").write_text(json.dumps(report,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)

if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    parser=argparse.ArgumentParser()
    parser.add_argument("--static",action="store_true")
    if parser.parse_args().static:print(json.dumps(collect(),ensure_ascii=False,indent=1))
    else:run()
