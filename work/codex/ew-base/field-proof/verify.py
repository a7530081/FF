from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="07a46f09"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([69898,69899,69900]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["level"]==80
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    slots={69898:[[1],[3,4,5],[9],[11,12,13],[18],[21],[23],[24]],
           69899:[[3],[4],[12,13],[16],[21],[22]],
           69900:[[3,4,5],[6,7,8,9],[10],[14],[19,20,21],[27],[36]]}[n]
    if n==69898:
        assert [tab["ITEM0"],tab["ITEM1"]]==[2003129,2003130]
        assert [x[3]for x in ops['IsEventItemUsable']if x[3] in ('ACTOR3','ACTOR4','ITEM0')]==['ACTOR3','ITEM0','ACTOR4','ITEM0']
        tr=ops['getNpcTradeItemInfo']
        assert tr[38][3]=='ITEM1' and tr[39][2]==1 and any(x[3]=='ACTOR5'for x in tr)
    else:
        assert tab['CUT_SCENE_N_01']==(2599 if n==69899 else 2600)
        assert ops['GetTodoArgs'][32 if n==69899 else 44][2]==(2 if n==69899 else 3)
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
            bit=0
            m,=set(marker)
            if kind in (10,5):
                level=field(slot,"ConditionValue")
                assert level in [v for key,v in tab.items() if key.startswith('ENEMY' if kind==5 else 'EVENTRANGE')]
                if kind==5:assert levels[level]==dict(Type=9,Object=actor,Territory=956)
                else:assert levels[level]["Territory"]==956
            elif levels[m]["Type"]==51:
                assert actor in [x["enpcBaseId"]for x in step["targetEnpc"]]+[x["eobjId"]for x in step["targetEobj"]]
                choices=[i for i,v in levels.items()if v==dict(Type=45 if actor==2011843 else 8,Object=actor,Territory=956)]
                if actor in (1038701,2011843):
                    assert not choices
                    level=0
                else:level,=choices
            else:
                assert levels[m]["Object"]==actor and levels[m]["Type"] in (8,45)
                level=m
            assert levels[m]["Territory"]==956
            area=levels[m]["Territory"]
            rows.append([stage,slot,kind,actor,level,m,bit,scene,area])
            generated.append("        new("+",".join(map(str,[n,*rows[-1]]))+"),")
    exp=400
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==exp and not k["rewards"]["systemRewards"]
    fixed=k["rewards"]["items"]
    assert [(x["itemId"],x["count"])for x in fixed]==([(35667,1)]if n==69899 else [])
    if fixed:assert t["Reward[0]"]==35667
    options=k["rewards"]["optionalItems"]
    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest,Items=[dict(Id=o["itemId"],Count=o["count"],Hq=o["hq"])for o in options]))
    fixed="new(35667,1,false)" if fixed else ""
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},{exp},[{fixed}],[{awards}]),\n")
assert len(proof)==3
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"ew-base/arrival-proof/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (PortEvidenceManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (FieldEvidenceManaged(questId)) return Refuse("'+action+'",questId,"fieldevidence-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","FieldEvidenceSettlement",body.replace("PaySun","PayFieldEvidence"))
patch=walking.write_patch(HERE/"fieldevidence.patch","EventFieldEvidence",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"ew-base/arrival-proof/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"fieldevidence.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==36 and result["denied"]>480,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
