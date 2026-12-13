from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="86892042"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([69176,69177,69181]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["level"]==(79 if n==69181 else 78)
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    if n==69176:
        trade=ops["getNpcTradeItemInfo"]
        for j,pc in enumerate((22,44,66)):
            assert tab[trade[pc-4][3]]==[1030240,1030243,1030244][j]
            assert tab[trade[pc][3]]==2002611 and trade[pc+1]==("LOADK",8,5,0)
            assert ev[270+21*j][3]=="GetQuestUI8"+["BL","AL","BH"][j]
            assert any(x[3]=="NpcTrade"for x in ops[f"OnScene{35+2*j:05d}"])
        assert ops["GetEventItems"][37][3]=="GetQuestUI8CH"
    elif n==69177:
        assert (tab["EOBJECT0"],tab["EOBJECT1"],tab["EVENTACTION0"])==(2010097,2010098,60)
        assert sum("_A1_"in str(x[3])for x in ops["OnScene00023"])==3
    else:
        assert tab["EVENTACTION0"]==12 and tab["CUTSCENE0"]==2055
        assert any(x[3]=="CUTSCENE0"for x in ops["OnScene00003"])
        assert [tab[ev[i][3]]for i in (38,44,50)]==[1027246,1027854,1027226]
        assert ops["GetTodoArgs"][21][3]=="GetQuestUI8AL" and ops["GetTodoArgs"][24][2]==3
    for step in k["steps"][1:]:
        stage=step["seq"]
        scene=0
        if stage==255:
            scene,=[int(f[7:]) for f,r in ops.items()if f.startswith("OnScene") and any(x[3]=="QuestReward" for x in r)]
            code=ops[f"OnScene{scene:05d}"]
            pc,=[i for i,x in enumerate(code) if x[3]=="QuestReward"]
            assert code[pc+6][3]=="QuestCompleted"

        marker=[i for ar in step["areaRows"]for i in ar["rows"]]
        area=(813 if stage==255 else 819) if n==69181 else 814
        slots={69176:[[3],[8],[33,34,35],[56]],69177:[[0],[9],[19],[30]],69181:[[0],[2,3,4],[5]]}[n][-1 if stage==255 else stage-1]
        for j,slot in enumerate(slots):
            a=f"QuestListenerParams[{slot}]."
            actor=t[a+"Listener"]
            kind=t[a+"QuestUInt8A"]
            assert t[a+"ActorSpawnSeq"]==stage and kind==1
            m=marker[j]
            assert actor in [z["enpcBaseId"]for z in step["targetEnpc"]]+[z["eobjId"]for z in step["targetEobj"]]
            level,=[i for i,l in levels.items()if l==dict(Type=45 if actor>=2000000 else 8,Object=actor,Territory=area)]
            if m!=level:assert levels[m]==dict(Type=51,Object=0,Territory=area)
            bit=0 if stage==255 or n==69181 and stage==2 else j+1
            if bit:assert any(tab.get(x[3])==actor and ev[i+11][3]=="GetQuestBitFlag8" and ev[i+13][2]==bit for i,x in enumerate(ev[:-13]))
            rows.append([stage,slot,kind,actor,level,m,bit,scene,area])
            generated.append("        new("+",".join(map(str,[n,*rows[-1]]))+"),")
    exp=400
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==exp and not k["rewards"]["systemRewards"]
    fixed=k["rewards"]["items"]
    assert [(o["itemId"],o["count"])for o in fixed]==([(27874,2)]if n==69176 else [])
    if fixed:assert t["Reward[0]"]==27874 and t["ItemCountReward[0]"]==2
    options=k["rewards"]["optionalItems"]
    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest,Items=[dict(Id=o["itemId"],Count=o["count"],Hq=o["hq"])for o in options]))
    fixed="new(27874,2,high)" if fixed else ""
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},{exp},[{fixed}],[{awards}]),\n")
assert len(proof)==3
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"shb-base/clear-69175/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (ClearVisitManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (CargoVisitManaged(questId)) return Refuse("'+action+'",questId,"cargovisit-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","CargoVisitSettlement",body.replace("PaySun","PayCargoVisit").replace("int choice,bool enabled=false","int choice,bool high,bool enabled=false"))
patch=walking.write_patch(HERE/"cargovisit.patch","EventCargoVisit",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"shb-base/clear-69175/verified.json")["patches"]]+[HAND/"fixed-quality-15/quality.patch",guard,pay,patch]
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
    (tree/"cargovisit.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==294 and result["high"]==72 and result["denied"]>480,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
