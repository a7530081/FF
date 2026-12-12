from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="38e4b490"
if not __debug__:raise RuntimeError()
sys.path.insert(0,str(WORK/"hw-base/67153-service"))
import walking
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,driver,read
scope.BASE=scope.full.BASE=BASE
proof=[]
short=b.module(HAND/"short-main")
sys.path.insert(0,str(WORK/"systems/solo-round2"))
import native
levels=native.rows("Level",["Type","Object","Territory"])
import subprocess
audit=b.module(WORK/"sb-base/68060-intro")
actors={1024065,1024066,1026845,1026804}
placements=[]
for zone in (621,737,829,418):
    _,buf,_,_,layers=audit.area_layout(zone)
    for l in layers:
        for o in l.get("objects",[]):
            at=o["at"]
            actor=audit.local.u32(buf,at+48)
            if actor in actors and audit.local.u32(buf,at)==8:
                assert levels[o["id"]]==dict(Type=8,Object=actor,Territory=zone)
                placements.append([zone,l["name"],at,actor,o["id"]])
assert placements==[[621,"QST_StmBdb111",65776,1024065,7074874],[621,"QST_StmBdf104",70160,1026804,7722044],
                    [737,"QST_StmBdb111",7228,1024066,7081665],[829,"QST_StmBdf105",13908,1026845,7739239]]
assert {i for i,v in levels.items()if v["Object"] in actors}=={x[-1]for x in placements}
meta=read(HAND/"objective-args/sources.json")
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([68508,68721]):
    src=meta[str(n)]
    f=short.m.registered((short.m.ARCH/src["raw"]).read_bytes())["IsAcceptEvent"]
    ev=ops["IsAcceptEvent"]
    for pc,slot,stage,actor in ([(134,11,4,1024065)] if n==68508 else [(56,4,2,1026845),(68,5,2,1026804)]):
        assert tab[ev[pc][3]]==actor==t[f"QuestListenerParams[{slot}].Listener"]
        assert t[f"QuestListenerParams[{slot}].ActorSpawnSeq"]==stage
        assert ev[pc+3][3]=="GetQuestUI8AL" and ev[pc+6]==("LT",1,7,260)
        assert f.consts[260-256]==1 and ev[pc+7:pc+11]==[("JMP",0,pc+9,0),("LOADBOOL",7,0,1),("LOADBOOL",7,1,0),("RETURN",7,2,0)]
        proof.append(dict(quest=n,slot=slot,actor=actor,compare=pc+6,limit=1,sha256=digest))
    for pc,slot,stage,marker,area in ([(128,10,4,7081922,737)]if n==68508 else [(50,3,2,9940107,418),(83,6,3,7775332,351)]):
        assert ev[pc][3]=="BASE_ID_TERRITORY_TYPE" and ev[pc+3][:3]==("LOADBOOL",7,1)
        assert t[f"QuestListenerParams[{slot}].Listener"]==5020000 and t[f"QuestListenerParams[{slot}].ActorSpawnSeq"]==stage
        assert levels[marker]==dict(Type=51,Territory=area,Object=0)
        assert marker in [i for a in k["steps"][stage]["areaRows"]for i in a["rows"]]
patch=walking.write_patch(HERE/"listener.patch","ReturnListener",(HERE/"Rule.cs.in").read_text(encoding="utf8"))
stack=[WORK/p for p in read(WORK/"sb-base/port-ledger/verified.json")["patches"]]+[patch]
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
def setup(tree):
    (tree/"rows.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["accepted"]==6 and result["denied"]>=50
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,layouts=placements,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
