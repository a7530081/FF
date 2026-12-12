from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="5de18c16"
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
plans=[]
import subprocess,difflib
sys.path.insert(0,str(WORK/"systems/solo-round2"))
import native
levels=native.rows("Level",["Type","Object","Territory"])
generated=[]
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([70488,70490,70491]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["level"]==(99 if n==70488 else 100)
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    slots={70488:[[0],[1],[3,4,5,6,7],[13],[16],[18],[24]],70490:[[2],[7],[12,13,14],[18],[26],[30],[34]],70491:[[2],[6],[10],[22],[26],[30],[31],[35]]}[n]
    defs=[(int(f[7:]),tab[r[i+1][3]])for f,r in ops.items()if f.startswith("OnScene")for i,x in enumerate(r)if x[3]=="PlayCutScene"]
    assert defs=={70488:[(20,3392),(23,3393)],70490:[(36,3396)],70491:[(30,3397),(36,3398)]}[n]
    assert k["issuer"]["territoryId"]==1192
    menus=[(int(f[7:]),next(z[2] for z in r[i+1:] if z[0]=="CALL")-3) for f,r in ops.items()if f.startswith("OnScene") for i,x in enumerate(r) if x[3]=="Menu"]
    assert menus=={70488:[(2,2),(16,2)],70490:[(23,2)],70491:[(29,5)]}[n]
    if n==70488:
        assert ops["GetTodoArgs"][32][2]==5 and "換裝" in k["steps"][3]["todos"][0]["text"]
        assert "SEQ_1" not in [x[3] for x in ev]
    elif n==70490:assert ops["GetTodoArgs"][32][2]==3
    else:
        assert "SEQ_6" not in [x[3] for x in ev]
        r=ops["OnScene00013"]
        assert r[:4]==[("LOADK",3+j,v,0) for j,v in enumerate([1,0,1,0])]
        assert not [x for x in r[4:79]if 3<=x[1]<=6]
        assert [(x[1],r[i+1][3])for i,x in enumerate(r)if x[3]=="GetFreeWorkU2"]==[(10+j,"SEQ3_OBJECT"+str(j+1))for j in range(4)]+[(14,"SEQ3_ANSWER")]
        for j in range(4):
            assert r[79+j*2:81+j*2]==[("EQ",0,10+j,3+j),("JMP",0,521,0)]
            s=ops[f"OnScene{17+j:05d}"]
            assert [s[i+1][3]for i,x in enumerate(s) if x[3]=="GetFreeWorkU2"]==[f"SEQ3_OBJECT{j+1}"]
        assert [i for i,x in enumerate(r)if x[3]=="ProgressTodo"]==[518] and r[52][3]=="CancelEventScene"
    def field(i,key):return t[f"QuestListenerParams[{i}].{key}"]
    assert len(slots)==len(k["steps"])-1
    for step in k["steps"][1:]:
        stage=step["seq"]
        scene=0
        if stage==255:
            scene,=[int(f[7:]) for f,r in ops.items()if f.startswith("OnScene") and any(x[3]=="QuestReward" for x in r)]
            code=ops[f"OnScene{scene:05d}"]
            pc,=[i for i,x in enumerate(code) if x[3]=="QuestReward"]
            assert code[pc+6][3]=="QuestCompleted"

        marker=[i for ar in step["areaRows"]for i in ar["rows"]]
        for slot in slots.pop(0):
            actor=field(slot,"Listener")
            kind=field(slot,"QuestUInt8A")
            assert field(slot,"ActorSpawnSeq")==stage
            territory=1192
            bit=slot-2 if n==70488 and stage==3 else 0
            if bit:
                assert any(tab.get(ev[j-11][3])==actor and ev[j-7][3]=="GetQuestUI8AL" and ev[j+2][2]==bit for j,x in enumerate(ev)if x[3]=="GetQuestBitFlag8")
            if (n,stage) in ((70488,1),(70490,3)):
                m=marker[0]
                assert set(marker)=={10398022 if n==70488 else 10398464}
                level,=[i for i,v in levels.items()if v==dict(Type=8,Object=actor,Territory=1192)]
            else:
                m,=[i for i in marker if levels[i]["Object"]==actor]
                level=m
            if stage==255:assert actor==k['receiver']['enpcBaseId']
            assert levels[m]["Territory"]==territory
            area=levels[m]["Territory"]
            rows.append([stage,slot,kind,actor,level,m,bit,scene,area])
            generated.append("        new("+",".join(map(str,[n,*rows[-1]]))+"),")
    exp=400 if n==70488 else 0
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==exp and not k["rewards"]["systemRewards"]
    fixed=k["rewards"]["items"]
    assert [(x["itemId"],x["count"])for x in fixed]=={70488:[],70490:[],70491:[(41760,2)]}[n]
    if fixed:assert (t["Reward[0]"],t["ItemCountReward[0]"])==(fixed[0]["itemId"],fixed[0]["count"])
    options=k["rewards"]["optionalItems"]
    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest,Plan=defs,Items=[dict(Id=o["itemId"],Count=o["count"],Hq=o["hq"])for o in options]))
    fixed=",".join("new(%d,%d,false)"%(x["itemId"],x["count"]) for x in fixed)
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},{exp},[{fixed}],[{awards}]),\n")
assert len(proof)==3
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"dt-base/memory-gates/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (MemoryGatesProofManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (CandleCheckProofManaged(questId)) return Refuse("'+action+'",questId,"candlecheckproof-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","CandleCheckProofSettlement",body.replace("PaySun","PayCandleCheckProof"))
patch=walking.write_patch(HERE/"candlecheckproof.patch","EventCandleCheckProof",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"dt-base/memory-gates/verified.json")["patches"]]+[guard,pay,patch]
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
    (tree/"candlecheckproof.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==180 and result["high"]==0 and result["denied"]>480,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
