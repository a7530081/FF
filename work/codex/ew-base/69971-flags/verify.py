"""Extra verification for 69971. No automatic selection of a winning object."""
from pathlib import Path
import sys,json,difflib
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="096a1cb8"
OLD=HERE.parent/"object-branches"
def collect():
    short=b.module(HAND/"short-main")
    (n,t,k,line,ref,ops,tab,seqs,digest),=short.sources([69971])
    prior=read(OLD/"verified.json")
    p,=[x for x in prior["plans"] if x["Id"]==n]
    assert p["Sha"]==digest and p["Prior"]==k["requirements"]["previous"]==[69970]
    assert p["Gil"]==t["GilReward"]==1109 and not p["Options"] and not p["Fixed"]
    ev=ops["IsAcceptEvent"]
    g=ops["GetGimmickState"]
    assert g[7][3]=="GetLayoutId" and g[28][3]=="IsBattleNpcTriggerOwner"
    assert [g[j] for j in (12,16,20,24)]==[("JMP",0,28,0)]*4
    assert g[34]==("RETURN",7,3,0)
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
import subprocess
def reviewed_catalog(tree):
    import shutil
    from hashlib import sha256
    stable=scope.full.stable
    temp=tree/"book"
    temp.mkdir()
    shutil.copyfile(stable.HERE/"stable.patch",tree/"stable.patch")
    stable.HERE=tree
    shared=stable.isolate(temp)
    full=shared.module("full",HAND/"full-named-catalog/verify.py")
    assert full.common is shared
    def compose(ref,name):
        full.BASE=ref
        dst=tree/name
        dst.mkdir()
        book,_,_,report=full.compose(dst)
        return shared.read(book/"catalog.json"),report["sha256"]
    old,original=compose("052d98a7","reviewed")
    assert original in {read(HAND/"multi-talk-audit/verified.json")["fullDigest"],"cb11a72a78e3f95847b7f8e4a7a8a060652ea86fe7dd6581dd216cd0be22dffc"}
    rows,current=compose(BASE,"whole")
    def playable(ref):
        return json.loads(subprocess.check_output(["git","show",ref+":data/original-client/quests/playable.json"],cwd=WORK))
    a,c=playable("052d98a7"),playable(BASE)
    extra=c["quests"][len(a["quests"]):]
    assert [x["questId"] for x in extra]==[66284,66086]
    assert dict(c,quests=c["quests"][:-2])==a
    replaced={x["questId"]:x for x in extra}
    assert len(rows["quests"])==5239 and rows["registered"] is False
    diff=[x["questId"] for x,y in zip(old["quests"],rows["quests"],strict=True) if x!=y]
    print("catalog diff",diff,original,current,flush=True)
    assert set(diff)==set(replaced)
    assert dict(old,quests=[replaced.get(x["questId"],x) for x in old["quests"]])==rows
    (tree/driver.BOOK).mkdir(exist_ok=True,parents=True)
    shared.write(tree/driver.BOOK/"complete.json",rows)
    (HERE/"catalog-check.json").write_text(json.dumps(dict(source="052d98a7",base=BASE,original=original,current=current,changed=diff,unchanged=5239-len(diff)),indent=1)+"\n",encoding="utf8")
scope.full.catalog=reviewed_catalog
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
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","routes")]==[324,1],result

    assert result["proofChecks"]==324*4*19
    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["bit-after","scene-order","object-selection","stage-four-credit","AL-timing","ledger","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
