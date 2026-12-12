"""Verify 69172 independent quiz receipts against local source rows and the isolated service."""
from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="e739709"

def collect():
    # Scope this fresh module to the old proposal's one 69172 row.
    old=b.module(HERE.parent/"multi-talk")
    old.routes={69172:old.routes[69172]}
    plans,_=old.collect()
    p,=plans
    assert [s["Scenes"] for s in p["Steps"]]==[[0,1],[10],[13,14,15],[18]]
    assert p["Fixed"]==[26870] and not p["Options"] and p["Gil"]==1000
    assert p["Steps"][2]["Actor"]==dict(Npc=1030223,Level=7935059,Area=814,Slot=11)
    assert p["Steps"][3]["Actor"]==dict(Npc=1027462,Level=7964307,Area=814,Slot=14)
    assert not any(s["Menu"] or s["Gate"] for s in p["Steps"])
    score=b.module(HERE.parent/"69172-score").collect()
    assert score["sha256"]==p["Sha"] and score["routes"]==read(HERE.parent/"69172-score/verified.json")["routes"]
    assert score["routes"]["1322"]==dict(result="threshold",scores=[4,6,9,12])
    assert score["routes"]["32"]==dict(result="cancel",scores=[1,0])
    short=b.module(HAND/"short-main")
    n,t,k,line,ref,ops,tab,seqs,digest=next(short.sources([69172]))
    assert digest==p["Sha"] and short.u.native("Item",{26870},{"Column27"})[26870]["Column27"] is False
    ev=ops["IsAcceptEvent"]
    assert [ev[i][3] for i in (113,116,120,127)]==["SEQ_2","ACTOR7","GetQuestUI8AL","GetQuestBitFlag8"]
    assert tab["ACTOR7"]==1030223 and ev[119][2]==ev[129][2]==1
    assert all(x[3]!="SEQ_FINISH"for x in ev)
    assert ops["IsTodoChecked"][23][3]=="GetQuestUI8AL"
    assert ops["OnScene00018"][694:696]==[("TEST",7,0,0),("JMP",0,723,0)]
    assert ops["OnScene00019"][268][3].endswith("_Q6_000_000") and ops["OnScene00019"][271]==("CALL",7,5,2)
    return plans,score

def run():
    scope.BASE=scope.full.BASE=BASE
    plans,extra=collect()
    def emit(v):
        if isinstance(v,dict):return "new("+",".join(emit(val) for key,val in v.items() if key not in ("Calls","Line","Sha"))+")"
        if isinstance(v,list):return "["+",".join(map(emit,v))+"]"
        return json.dumps(v)
    rows=",\n        ".join(str(p["Id"])+"=>"+emit(p) for p in plans)+","
    sys.path.insert(0,str(WORK/"hw-base/67153-service"))
    import walking
    patch=walking.write_patch(HERE/"quiz69172.patch","Quiz69172Journey",(HERE/"Quiz69172Journey.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"quiz69172.json").write_text(json.dumps(plans),encoding="utf8")
        (tree/"quiz-cases.json").write_text(json.dumps(extra["routes"]),encoding="utf8")
        fixture=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding="utf8")
        fixture=fixture.replace("int prior,int level","int[] prior,int level").replace("QRules().Catalog.Find(prior)==null","prior.Any(x=>QRules().Catalog.Find(x)==null)").replace("log.Completed.Add(prior);","foreach(var id in prior)log.Completed.Add(id);").replace("single immediate prerequisite","immediate prerequisites")
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_text(fixture,encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","threshold","cancel")]==[1,97,86],result
    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,scoreSource="../69172-score/verified.json",
                open=["scene-19","host-cancellation","dispatch","work-sync","active-placements","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
