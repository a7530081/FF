"""67131 payment. Recheck primary evidence, then replay in a private offline build."""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import sys

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
HW=HERE.parent
WORK=HW.parent
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import driver,scope,read
BASE="b0bd7137"

def collect():
    bridge=HW/"67131-bridge"
    prior=read(bridge/"verified.json")
    checked=b.module(bridge).collect()
    assert prior==dict(json.loads(json.dumps(checked)),synthetic=True,
                       result=dict(checks=408,denied=384,looks=8,wins=4,arrivals=4))
    short=b.module(HAND/"short-main")
    (n,t,q,_,_,ops,tab,_,digest),=short.sources([67131])
    assert digest==prior["scriptSha256"] and n==67131
    assert [t[k] for k in ("ClassJobLevel[0]","ClassJobCategory0","IssuerStart","IssuerLocation",
            "TargetEnd","TodoParams[4].ToDoLocation[0]","QuestListenerParams[7].Listener",
            "QuestListenerParams[7].ActorSpawnSeq","GilReward","ExpFactor")]==[
            50,142,1012364,5857542,1012367,5858018,1012367,255,1220,400]
    assert [v for k,v in t.items() if k.startswith("PreviousQuest[") and v]==q["requirements"]["previous"]==[67130]
    assert q["requirements"]["previousJoin"]=="all" and q["level"]==50
    reward=q["rewards"]
    assert [reward[f] for f in ("gil","expFactor","items","optionalItems","systemRewards")]==[1220,400,[],[],[]]
    cat=short.u.native("ClassJobCategory",{142})[142]
    assert cat["Column0"]==q["requirements"]["categoryName"]=="戰鬥精英和魔法導師（除設限特職）"
    jobs=short.u.native("ClassJob",{1,7,8,19,35,36,37,42})
    assert [jobs[i]["Column1"]for i in (1,7,8,19,35,36,37,42)]==["GLA","THM","CRP","PLD","RDM","BLU","GNB","PCT"]
    category=[i for i in range(45) if cat[f"Column{i+1}"] is True]
    assert category==[*range(1,8),*range(19,36),*range(37,43)]
    lv=short.u.native("Level",{5857542,5858018})
    for role,base,level in (("issuer",1012364,5857542),("receiver",1012367,5858018)):
        target=q[role]
        assert (target["enpcBaseId"],target["territoryId"],target["levelRow"])==(base,401,level)
        assert [lv[level][f]for f in ("Object","Type","Territory")]==[base,8,401]
    calls=[(int(f[-5:]),i,v[3])for f,r in ops.items()if f.startswith("OnScene")
           for i,v in enumerate(r)if v[0]=="SELF" and v[3] in
           ("QuestOffer","QuestAccepted","PlayCutScene","CreateObject","QuestReward","QuestCompleted")]
    assert sorted(calls)==[(0,3,"QuestOffer"),(1,47,"QuestAccepted"),(10,2,"PlayCutScene"),
                           (11,0,"CreateObject"),(11,268,"QuestReward"),(11,276,"QuestCompleted")]
    assert tab[ops["OnScene00010"][3][3]]==794 and tab[ops["OnScene00011"][1][3]]==2006048
    assert ops["OnScene00011"][273]==("JMP",0,291,0)
    assert ops["IsAcceptEvent"][56][3]=="SEQ_FINISH" and tab[ops["IsAcceptEvent"][59][3]]==1012367
    assert ops["IsAcceptEvent"][62]==("LOADBOOL",7,1,0)
    files=prior["patches"]+["hw-base/67131-payment/payment.patch"]
    assert len(set(files))==len(files)
    return dict(base=BASE,quest=67131,level=50,previous=67130,category=142,allowed=category,
                steps=[0,1,2,3,4,255],scenePC=sorted(calls),scriptSha256=digest,patches=files,
                sha256LF={p:hashlib.sha256((WORK/p).read_text(encoding="utf8").encode()).hexdigest() for p in files},
                registered=False,enabled=False,live=False,expFactor=400,gil=1220,
                open=["host-authority","per-point-actions","cast-and-dispatch","arrival-film-timing",
                      "actual-battle","trusted-history-retention","job-change","class-column-mapping","live"])

def run():
    report=collect()
    scope.BASE=scope.full.BASE=BASE
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        assert all(i in book for i in (67129,67130,67131))
        assert not book[67131]["enabled"]
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
        (tree/"category142.json").write_text(json.dumps(report["allowed"]),encoding="utf8")
    result=driver.replay(HERE,BASE,[WORK/p for p in report["patches"]],setup,b.module(HAND/"contact-settlement").extra())
    assert result==dict(checks=298,denied=219,paid=2,expired=2,replayed=9,retries=result["retries"]),result
    assert 0<=result["retries"]<=12
    report.update(synthetic=True,result=result)
    (HERE/"verified.json").write_text(json.dumps(report,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)

if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    parser=argparse.ArgumentParser()
    parser.add_argument("--static",action="store_true")
    if parser.parse_args().static:print(json.dumps(collect(),ensure_ascii=False,indent=1))
    else:run()
