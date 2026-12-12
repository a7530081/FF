"""69987 conditional host dispatch and synchronized objective evidence."""
from pathlib import Path
import sys,shutil,json,struct,math
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="ba05409"

def collect():
    legacy=b.module(HERE.parent/"multi-talk")
    assert legacy.routes[69987]==[[0,1],[2],[4,5],[11],[20],[24],[33]]
    # These are candidates, not a dispatch map. Require the host to attest each one.
    legacy.routes={69987:[[0,1],[2],[4,5],[11],[17],[18],[33]]}
    plans,extra=legacy.collect()
    p,=plans
    assert not p["Fixed"] and not p["Options"] and p["Gil"]==1595
    short=b.module(HAND/"short-main")
    n,t,k,line,ref,ops,tab,seqs,digest=next(short.sources([69987]))
    assert digest==p["Sha"]
    assert [(s["Actor"]["Npc"],s["Actor"]["Slot"],s["Movies"])for s in p["Steps"]if s["Stage"]==4]==[(1039823,13,[2706]),(1039825,14,[2707])]
    candidates=[]
    for j,(scene,pc,key,field,start) in enumerate([(17,7,"ALIS","BH",140),(18,14,"ALPH","AL",168)]):
        define="PLANDEF_FWINDEX_U8_1_"+key+"_CHECKED"
        sceneOps=ops[f"OnScene{scene:05d}"]
        assert sceneOps[2][3]=="PlayCutScene" and tab[sceneOps[3][3]]==2706+j
        assert sceneOps[pc-2:pc+6]==[("SELF",3,0,"EndCutScene"),("CALL",3,2,1),("SELF",3,0,"SetFreeWorkBitFlag"),
             ("GETTABLE",5,0,define),("LOADK",6,1,0),("CALL",3,4,1),("SELF",3,0,"SyncWorkOperation"),("CALL",3,2,1)]
        for hook in ("IsAcceptEvent","IsAnnounce"):
            r=ops[hook]
            assert r[137][3]=="SEQ_4" and r[start][3]==f"ACTOR{5+j}"
            assert r[start+3][3]=="IsQuestEffect" and r[start+4][3]==f"EFFECT{j}"
            assert r[start+6]==("LOADBOOL",11,0,0) and r[start+8]==("TEST",7,0,0)
            assert r[start+10][2]==1 and r[start+11][3]=="GetQuestUI8"+field
            assert r[start+18][3]=="GetQuestBitFlag8" and r[start+20][2]==j+1
            assert r[start+22]==("EQ",1,9,False) and r[start+23][2]==start+25
        assert ops["IsTodoChecked"][45+j*11][3]=="GetQuestUI8"+field
        assert ops["GetTodoArgs"][37+j*8][3]=="GetQuestUI8"+field
        candidates.append(dict(scene=scene,write=pc,define=define,sync=pc+4,mode=False,field=field,bit=j+1))
    for slot,npc,lv,pc in [(16,1041252,9061723,215),(20,1041255,9061726,267)]:
        assert t[f"QuestListenerParams[{slot}].Listener"]==npc and t[f"QuestListenerParams[{slot}].ActorSpawnSeq"]==4
        assert ops["IsAcceptEvent"][pc]==("LOADBOOL",11,1,0)
        point=short.u.native("Level",{lv})[lv]
        assert (point["Object"],point["Territory"],point["Type"])==(npc,962,8)
    for scene in (20,24,35,37):
        assert not any(x[3] in ("SetFreeWorkBitFlag","SyncWorkOperation")for x in ops[f"OnScene{scene:05d}"])
    for i in range(3):
        assert tab[f"EOBJECT{i}"]==t[f"QuestListenerParams[{26+i}].Listener"]==2012348+i
    for name in ("OnSetupGimmickSharedGroup","OnHideGimmickSharedGroup"):
        r=ops[name]
        assert all(r[i-1][0]=="LOADNIL" for i,x in enumerate(r)if x[0]=="RETURN" and x[2]==2)
    extra[n].update(candidates=candidates,dispatch="OPEN",sharedObjects="nil cannot prove activation")
    return plans,extra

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
    patch=walking.write_patch(HERE/"effects69987.patch","Effects69987Journey",(HERE/"Effects69987Journey.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"effects69987.json").write_text(json.dumps(plans),encoding="utf8")
        fixture=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding="utf8")
        fixture=fixture.replace("int prior,int level","int[] prior,int level").replace("QRules().Catalog.Find(prior)==null","prior.Any(x=>QRules().Catalog.Find(x)==null)").replace("log.Completed.Add(prior);","foreach(var id in prior)log.Completed.Add(id);").replace("single immediate prerequisite","immediate prerequisites")
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_text(fixture,encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","orders")]==[2,2] and result["confirmed"]==4,result
    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["effect-identity","visibility","scene-17-18-dispatch","object-activation","bit-persistence","counter-sync","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
