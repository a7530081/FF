"""Extra verification for 69971. No automatic selection of a winning object."""
from pathlib import Path
import sys,json,difflib
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="ba05409"
OLD=HERE.parent/"object-branches"
def collect():
    short=b.module(HAND/"short-main")
    (n,t,k,line,ref,ops,tab,seqs,digest),=short.sources([69971])
    prior=read(OLD/"verified.json")
    p,=[x for x in prior["plans"] if x["Id"]==n]
    assert p["Sha"]==digest and p["Prior"]==k["requirements"]["previous"]==[69970]
    assert p["Gil"]==t["GilReward"]==1109 and not p["Options"] and not p["Fixed"]
    ev=ops["IsAcceptEvent"]
    proof=[]
    for stage,scene in enumerate([6,16,26,36],1):
        r=ops[f"OnScene{scene:05d}"]
        pcs=[i for i,x in enumerate(r) if x[3] in ("ProgressTodo","SyncWorkOperation")]
        if stage<4:
            pc=[25,582,40][stage-1]
            assert pcs==[pc,pc+2] and [r[i][3] for i in pcs]==["ProgressTodo","SyncWorkOperation"]
            assert all(r[i][0]=="SELF" and r[i+1]==("CALL",r[i][1],2,1) for i in pcs)
        else:assert not pcs and r[908][3]=="SystemTalk"
        steps=[s for s in p["Steps"] if s["Stage"]==stage]
        assert len(steps)==3 and ev[41+90*(stage-1)][3]==f"SEQ_{stage}"
        for j,s in enumerate(steps):
            i=44+90*(stage-1)+21*j
            actor=s["Actor"]
            a=actor["Npc"]
            assert ev[i][3]==f"EOBJECT{3*(stage-1)+j}" and tab[ev[i][3]]==a==2012155+3*(stage-1)+j
            assert ev[i+3][2]==1 and ev[i+4][3]=="GetQuestUI8AL" and ev[i+7][0]=="LE"
            assert ev[i+11][3]=="GetQuestBitFlag8" and ev[i+13][2]==j+1 and ev[i+15][3] is False
            slot=actor["Slot"]
            assert [t[f"QuestListenerParams[{slot}].{x}"] for x in ["Listener","ActorSpawnSeq","QuestUInt8A"]]==[a,stage,1]
            loc=short.u.native("Level",{actor["Level"]})[actor["Level"]]
            assert (loc["Object"],loc["Type"],loc["Territory"])==(a,45,actor["Area"])
            assert s["Scenes"]==[scene]
            proof.append(dict(actor=actor,stage=stage,bit=j+1,pc=i,candidateScene=scene,calls=pcs))
    return [p],proof
def run():
    plans,extra=collect()
    scope.BASE=scope.full.BASE=BASE
    stack=[WORK/x for x in read(OLD/"verified.json")["patches"]]
    lines=stack[-1].read_text(encoding="utf8").splitlines(keepends=True)
    path=lines[3].strip().removeprefix("+++ b/")
    assert path=="src/Reimagined.Runs/OrbitObjectJourney.cs"
    old="".join(x[1:] for x in lines[5:])
    insert=(HERE/"SearchProof.cs.in").read_text(encoding="utf8")
    new=old.replace("    public QuestOutcome OrbitObjectVisit",insert+"\n    public QuestOutcome OrbitObjectVisit")
    anchor='        return store.Mutate(op,new {kind="orbitobject-talk",op.CharacterId,k,stage,v,r.Counter,answer,r.Answers},state=>{'
    assert old.count(anchor)==1
    new=new.replace(anchor,'''        var proof=k.Quest==69971 ? searchCapture?.Invoke(k,stage) : null;
        if(!SearchConfirmed(op,k,stage,s.Actor,proof))return Refuse("interact",k.Quest,"missing-search-proof");
        object payload=k.Quest==69971 ? new {kind="search-sync",op.CharacterId,k,stage,v,proof} :
            new {kind="orbitobject-talk",op.CharacterId,k,stage,v,r.Counter,answer,r.Answers};
        return store.Mutate(op,payload,state=>{
            if(k.Quest==69971 && (!SameRoute(op,k,stage) || !SearchConfirmed(op,k,stage,s.Actor,proof)))
                return Refuse("interact",k.Quest,"expired-search-proof");''')
    patch=HERE/"search-sync.patch"
    patch.write_text("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path)),encoding="utf8",newline="\n")
    stack.append(patch)
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"orbitobject.json").write_text(json.dumps(plans),encoding="utf8")
        fixture=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding="utf8")
        fixture=fixture.replace("int prior,int level","int[] prior,int level").replace("QRules().Catalog.Find(prior)==null","prior.Any(x=>QRules().Catalog.Find(x)==null)").replace("log.Completed.Add(prior);","foreach(var id in prior)log.Completed.Add(id);").replace("single immediate prerequisite","immediate prerequisites")
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_text(fixture,encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","routes")]==[81,1],result

    assert result["proofChecks"]==81*4*12
    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["scene-order","object-selection","stage-four-credit","AL-timing","ledger","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
