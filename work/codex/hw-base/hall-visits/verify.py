from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="7d2d920a"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([67767,67773,67774]):
    assert not k["enabled"] and k["requirements"]["previous"]==[67699 if n==67767 else n-1]
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    rows=[]
    if n==67767:
        assert ops["GetTodoArgs"][29][3]=="GetQuestUI8AH" and ops["GetTodoArgs"][32][2]==5
    if n==67774:
        assert tab["TERRITORYTYPE0"]==428 and tab["ITEM0"]==2001945
        assert ops["OnScene00005"][15][3]=="YesNo" and ops["OnScene00030"][30][3]=="YesNo"
        assert ops["OnScene00030"][35][3]=="CancelEventScene" and tab[ops["OnScene00031"][3][3]]==1149
        assert ops["OnScene00009"][30][3]=="Menu" and ops["OnScene00018"][43][3]=="NpcTrade"
        assert ops["getNpcTradeItemInfo"][27][2]==1 and ops["GetEventItems"][36][3]=="GetQuestUI8BH"
    for step in k["steps"][1:]:
        stage=step["seq"]
        scene=0
        if stage==255:
            scene,=[int(f[7:]) for f,r in ops.items()if f.startswith("OnScene") and any(x[3]=="QuestReward"for x in r)]
            assert any(x[3]=="QuestCompleted"for x in ops[f"OnScene{scene:05d}"])
        if n==67774:
            scene={2:9,4:18,6:31}.get(stage,scene)
            if stage in (1,6):
                assert t[f"QuestListenerParams[{3 if stage==1 else 27}].Listener"]==1011223
                rows.append(dict(Stage=stage,Npc=1011223,Level=5820725,Area=418,Slot=3 if stage==1 else 27,
                    Marker=0,Origin=0,Bit=0 if stage==1 else 1,Action=0,Scene=5 if stage==1 else 30))
        for a in step["targetEnpc"]:
            npc=a["enpcBaseId"]
            level=a["levelRow"]
            marker=origin=0
            if not level:
                marker,=step["areaRows"][0]["rows"]
                m=levels[marker]
                assert m["Type"]==51 and m["Object"]==0
                origin=m["Territory"]
                level,=[i for i,l in levels.items() if l==dict(Type=8,Object=npc,Territory=origin)]
            area=levels[level]["Territory"]
            assert levels[level]==dict(Type=8,Object=npc,Territory=area)
            slot,=[i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==npc and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
            bit=0 if stage==255 or len(step["targetEnpc"])>1 else 1
            rows.append(dict(Stage=stage,Npc=npc,Level=level,Area=area,Slot=slot,Marker=marker,Origin=origin,Bit=bit,Action=0,Scene=scene))
    for row in rows:generated.append("        new("+",".join(map(str,[n,*row.values()]))+"),")
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==20 and not k["rewards"]["items"] and not k["rewards"]["systemRewards"]
    options=k["rewards"]["optionalItems"]
    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest,Items=[dict(Id=o["itemId"],Count=o["count"],Hq=o["hq"])for o in options]))
    fixed=""
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},20,[{fixed}],[{awards}]),\n")
assert len(proof)==3
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"hw-base/cave-trades/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (CaveManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (HallManaged(questId)) return Refuse("'+action+'",questId,"hall-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","HallSettlement",body.replace("PaySun","PayHall"))
patch=walking.write_patch(HERE/"hall.patch","EventHall",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"hw-base/cave-trades/verified.json")["patches"]]+[guard,pay,patch]
import hashlib
needed={x["Id"] for p in proof if p["Id"]!=67767 for x in p["Items"] if x["Id"]!=5825}
assert len(needed)==8
projected,_=json.loads(subprocess.check_output([sys.executable,"-B","-X","utf8",str(HAND/"reward-row-replay/verify.py"),"--project"],cwd=WORK.parents[1]))
extra=[x for x in projected if x["id"] in needed]
assert {x["id"] for x in extra}==needed and len(extra)==8
hashes={x["id"]:hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False).encode()).hexdigest() for x in extra}
def setup(tree):
    file=tree/"data/original-client/items/items.json"
    catalog=read(file)
    assert not needed.intersection(x["id"] for x in catalog["rows"])
    catalog["rows"].extend(extra)
    file.write_bytes(json.dumps(catalog,ensure_ascii=False).encode())
    (tree/"hall.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==40 and result["high"]==0 and result["denied"]>1000,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,projected=hashes,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
