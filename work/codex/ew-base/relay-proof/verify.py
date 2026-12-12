from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="38db9f2a"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([69908,69909,69910]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["level"]==80
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    slots={69908:[[0],[15],[19],[22,24,23],[27,29,28],[32,34,33],[37,39,38],[42],[44]],
           69909:[[0,1,2,3],[4],[5],[6],[8],[9]],
           69910:[[0],[4],[8,9,10],[17],[26],[35],[45]]}[n]
    if n==69908:
        assert tab['CUTSCENE0']==2607 and tab['ITEM0']==2003181
        tr=ops['getNpcTradeItemInfo']
        assert [tr[i][3]for i in (39,42,46)]==['SEQ_FINISH','ACTOR19','ITEM0'] and tr[47][2]==1
        assert tab['ACTOR19']==1038635
        menu=ops['OnScene00018']
        pc,=[i for i,x in enumerate(menu)if x[3]=='Menu']
        assert all('_A1_'in menu[pc+i][3]for i in (2,3,4))
        for j in range(4):
            start=next(i for i,x in enumerate(ev)if x[3]==f'SEQ_{4+j}')
            end=next(i for i,x in enumerate(ev)if x[3]==f'SEQ_{5+j}')
            names=[x[3]for x in ev[start:end]]
            for key in [f'ACTOR{20+j}',f'ACTOR{21+j}',f'EVENTRANGE{j}']:
                assert names[names.index(key)+4]==f'EFFECT{j}'
    if n==69909:assert tab['CUTSCENE0']==2608
    if n==69910:assert ops["GetTodoArgs"][32][2]==3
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
            if n==69908 and 4<=stage<=7:
                m=field(slot,"ConditionValue") if kind==10 else next(i for i in marker if levels[i]["Object"]==actor)
                bit=stage-3
            else:m,={i for i in marker if levels[i]["Object"]==actor or levels[i]["Type"]==51 or kind==5}
            if kind in (10,5):
                level=field(slot,"ConditionValue")
                assert level in [v for key,v in tab.items() if key.startswith('ENEMY' if kind==5 else 'EVENTRANGE')]
                if kind==5:assert levels[level]==dict(Type=9,Object=actor,Territory=957)
                else:assert levels[level]["Territory"]==957
            elif levels[m]["Type"]==51:
                assert actor in [x["enpcBaseId"]for x in step["targetEnpc"]]+[x["eobjId"]for x in step["targetEobj"]]
                level,=[i for i,v in levels.items()if v==dict(Type=45 if actor>=2000000 else 8,Object=actor,Territory=957)]
            else:
                assert levels[m]["Object"]==actor and levels[m]["Type"] in (8,45)
                level=m
            assert levels[m]["Territory"]==957
            area=levels[m]["Territory"]
            rows.append([stage,slot,kind,actor,level,m,bit,scene,area])
            generated.append("        new("+",".join(map(str,[n,*rows[-1]]))+"),")
    exp=400
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==exp and not k["rewards"]["systemRewards"]
    fixed=k["rewards"]["items"]
    assert not fixed
    options=k["rewards"]["optionalItems"]
    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest,Items=[dict(Id=o["itemId"],Count=o["count"],Hq=o["hq"])for o in options]))
    fixed=""
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},{exp},[{fixed}],[{awards}]),\n")
assert len(proof)==3
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"ew-base/shore-proof/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (ShoreEvidenceManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (RelayProofManaged(questId)) return Refuse("'+action+'",questId,"relayproof-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","RelayProofSettlement",body.replace("PaySun","PayRelayProof"))
patch=walking.write_patch(HERE/"relayproof.patch","EventRelayProof",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"ew-base/shore-proof/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"relayproof.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==18 and result["denied"]>480,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
