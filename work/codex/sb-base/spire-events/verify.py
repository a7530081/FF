from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="fe14a9af"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([68490,67994]):
    assert not k["enabled"] and k["requirements"]["previous"]==[67992 if n==68490 else 67993]
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    rows=[]
    def row(s,slot,kind,actor,level,condition=0,item=0):
        a=f"QuestListenerParams[{slot}]."
        assert [t[a+field] for field in ["ActorSpawnSeq","QuestUInt8A","Listener","ConditionType","ConditionValue"]]==[s,kind,actor,1 if item else 3 if condition else 0,condition]
        typ={9:51,10:49,5:9,1:45 if actor==2008681 else 8}[kind]
        assert levels[level]==dict(Type=typ,Object=0 if item else actor,Territory=620)
        rows.append([s,slot,kind,actor,level,condition,item])
    if n==68490:
        for i,(actor,name,item) in enumerate([(7447,5700,2002391),(7450,5703,2002392)]):
            assert (tab[f"ENEMY{i}"],tab[f"ITEM{i}"])==(actor,item)
            assert k["steps"][1]["todos"][i]["qty"]==1 and k["steps"][1]["areaRows"][i]["rows"]==[7018281+i]
            row(1,i,9,actor,7018281+i,name,item)
        assert [ops["GetEventItems"][i][3] for i in [14,15,19,20,30,31,35,36]]==["ITEM0","GetQuestUI8BL","ITEM1","GetQuestUI8CH","ITEM0","GetQuestUI8BH","ITEM1","GetQuestUI8BL"]
        assert ops["OnScene00003"][36][3]=="NpcTrade"
        row(255,3,1,1020842,6794598)
    else:
        row(1,4,1,2008681,7020642)
        for stage,slot,zone,enemies in [(2,9,6840940,[(7514,7021915),(7514,7021917)]),(3,24,6875129,[(8047,7022968),(7555,7005944),(8047,7022969)])]:
            assert tab[f"EVENTRANGE{stage-2}"]==zone and k["steps"][stage]["todos"][0]["qty"]==len(enemies)
            row(stage,slot,10,5000000,zone,zone)
            for j,(actor,pos) in enumerate(enemies):
                assert tab[f"ENEMY{2*(stage-2)+j}"]==pos
                row(stage,slot+1+j,5,actor,pos,pos)
        row(4,39,1,1020380,6840340)
        row(255,46,1,1020382,6840349)
    assert k["steps"][-1]["targetEnpc"][0]["enpcBaseId"]==rows[-1][3]
    reward=ops["OnScene00004" if n==68490 else "OnScene00049"]
    pc,=[i for i,x in enumerate(reward) if x[3]=="QuestReward"]
    assert reward[pc+6][3]=="QuestCompleted"
    for values in rows:generated.append("        new("+",".join(map(str,[n,*values]))+"),")
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==400 and not k["rewards"]["items"] and not k["rewards"]["systemRewards"]
    options=k["rewards"]["optionalItems"]
    assert not options
    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest,Items=[dict(Id=o["itemId"],Count=o["count"],Hq=o["hq"])for o in options]))
    fixed=""
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},400,[{fixed}],[{awards}]),\n")
assert len(proof)==2
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"sb-base/river-crossings/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (RiverManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (SpireManaged(questId)) return Refuse("'+action+'",questId,"spire-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","SpireSettlement",body.replace("PaySun","PaySpire"))
patch=walking.write_patch(HERE/"spire.patch","EventSpire",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"sb-base/river-crossings/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"spire.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==14 and result["denied"]>700,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
