from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="7a1fa0e8"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([68033,68471]):
    assert not k["enabled"] and k["requirements"]["previous"]==[68032 if n==68033 else 68033] and k["level"]==64
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    if n==68033:
        assert [tab[f"ITEM{i}"]for i in range(3)]==[2002070,2002072,2002073]
        for pc,stage,actor in [(9,3,1020049),(28,6,1020050)]:
            u=ops["IsEventItemUsable"]
            assert u[pc][3]==f"SEQ_{stage}" and tab[u[pc+3][3]]==actor and u[pc+6][3]=="ITEM0"
            assert u[pc+9][3]=="GetQuestBitFlag8" and u[pc+11][2]==1
        fields=[x[3] for x in ops["GetEventItems"] if isinstance(x[3],str) and (x[3].startswith("ITEM") or x[3].startswith("GetQuestUI"))]
        a=["ITEM0","GetQuestUI8BH"]
        b1=["ITEM1","GetQuestUI8BL"]
        c=["ITEM2","GetQuestUI8CH"]
        assert fields==a+(a+b1)*3+(a+b1+c)*3+["ITEM1","GetQuestUI8BH","ITEM2","GetQuestUI8BL"]*2
        assert [tab[ops[f"OnScene{scene:05d}"][pc][3]]for scene,pc in [(22,9),(26,18)]]==[1428,1429]
    else:
        menu=ops["OnScene00002"]
        assert menu[387][3]=="Menu" and menu[391][0]=="CALL" and all("_A1_" in menu[i][3]for i in (389,390))
    for step in k["steps"][1:]:
        stage=step["seq"]
        scene=0
        if stage==255:
            scene,=[int(f[7:])for f,r in ops.items()if f.startswith("OnScene") and any(x[3]=="QuestReward" for x in r)]
            code=ops[f"OnScene{scene:05d}"]
            pc,=[i for i,x in enumerate(code) if x[3]=="QuestReward"]
            assert code[pc+6][3]=="QuestCompleted"

        targets=step["targetEnpc"]+step["targetEobj"]
        for j,target in enumerate(targets):
            actor=target.get("enpcBaseId",target.get("eobjId"))
            kind=8 if n==68033 and stage in (3,6) else 1
            slot,=[i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==actor and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage and t[f"QuestListenerParams[{i}].QuestUInt8A"]==kind]
            marker=step["areaRows"][0]["rows"][j]
            spec=dict(Type=45 if actor>=2000000 else 8,Object=actor,Territory=614)
            level=target["levelRow"]
            if level is None:level,=[i for i,l in levels.items() if l==spec]
            assert levels[level]==spec and (level==marker or levels[marker]==dict(Type=51,Object=0,Territory=614))
            bit=0 if stage==255 else j+1
            if bit:
                idx,=[i for i,x in enumerate(ev) if x[3]==f"SEQ_{stage}"]
                end=next((i for i,x in enumerate(ev)if i>idx and str(x[3]).startswith("SEQ_")),len(ev))
                pc,=[i for i in range(idx,end-13) if tab.get(ev[i][3])==actor and ev[i+11][3]=="GetQuestBitFlag8"]
                field="AL"
                assert ev[pc+4][3]=="GetQuestUI8"+field and ev[pc+3][2]==1 and ev[pc+13][2]==bit
            rows.append([stage,slot,kind,actor,level,marker,bit,scene])
            generated.append("        new("+",".join(map(str,[n,*rows[-1]]))+"),")
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==400 and not k["rewards"]["items"] and not k["rewards"]["systemRewards"]
    options=k["rewards"]["optionalItems"]
    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest,Items=[dict(Id=o["itemId"],Count=o["count"],Hq=o["hq"])for o in options]))
    fixed=""
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},400,[{fixed}],[{awards}]),\n")
assert len(proof)==2
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"sb-base/watch-posts/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (WatchManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (CarryManaged(questId)) return Refuse("'+action+'",questId,"carry-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","CarrySettlement",body.replace("PaySun","PayCarry"))
patch=walking.write_patch(HERE/"carry.patch","EventCarry",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"sb-base/watch-posts/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"carry.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==40 and result["denied"]>1600,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
