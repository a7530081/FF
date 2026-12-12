from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="4c2b736e"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([68820,68821,68822]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["level"]==70
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    movies={int(f[7:]):[tab[r[i+1][3]]for i,x in enumerate(r) if x[3]=="PlayCutScene"]for f,r in ops.items()if f.startswith("OnScene") and any(x[3]=="PlayCutScene"for x in r)}
    assert movies=={68820:{15:[1964]},68821:{8:[1965]},68822:{7:[1966],34:[1967]}}[n]
    if n==68820:
        assert [tab[ev[i][3]]for i in (8,50,63)]==[7929528,8036760,7929737]
        assert ev[66][2]==1 and ev[67][3]=="GetQuestUI8AL" and ev[70][0]=="LT"
        assert ops["GetTodoArgs"][61][3]=="GetQuestUI8AH" and ops["GetTodoArgs"][64][2]==3
        assert not any(x[3] in ["SEQ_1","SEQ_4"]for x in ev)
    if n==68821:
        assert sum("_A1_" in str(x[3])for x in ops["OnScene00001"])==2
        assert not any(x[3]=="SEQ_3" for x in ev)
    if n==68822:
        assert tab["TERRITORYTYPE0"]==820 and ev[74][3]=="BASE_ID_TERRITORY_TYPE"
        assert [tab[f"ITEM{i}"]for i in range(2)]==[2002700,2002575]
        assert ops["getNpcTradeItemInfo"][30][3]=="ITEM0" and ops["getNpcTradeItemInfo"][31][2]==1
        assert ops["OnScene00013"][39][3]=="NpcTrade"
        assert sum("_A1_" in str(x[3])for x in ops["OnScene00028"])==3
        usable=ops["IsEventItemUsable"]
        assert [usable[i][3]for i in [9,12,15,18]]==["SEQ_7","ACTOR9","ITEM1","GetQuestBitFlag8"] and usable[20][2]==1
        assert [ev[i][2]for i in (174,195,216)]==[1,2,3]
    for step in k["steps"][1:]:
        stage=step["seq"]
        scene=0
        if stage==255:
            scene,=[int(f[7:]) for f,r in ops.items()if f.startswith("OnScene") and any(x[3]=="QuestReward" for x in r)]
            code=ops[f"OnScene{scene:05d}"]
            pc,=[i for i,x in enumerate(code) if x[3]=="QuestReward"]
            assert code[pc+6][3]=="QuestCompleted"

        marker=[i for ar in step["areaRows"]for i in ar["rows"]]
        area=814 if n!=68822 or stage==1 else 820
        slots={68820:[[0],[1],[5,6],[10],[11],[13],[16,17,18],[20]],68821:[[0],[2],[4],[5],[7],[10]],
               68822:[[1],[4],[6],[9],[10],[12,13,14],[17,18],[21],[23],[26]]}[n][-1 if stage==255 else stage-1]
        for j,slot in enumerate(slots):
            a=f"QuestListenerParams[{slot}]."
            assert t[a+"ActorSpawnSeq"]==stage
            actor=t[a+"Listener"]
            kind=t[a+"QuestUInt8A"]
            m=marker[j] if len(marker)==len(slots) else marker[0]
            bit=0
            if actor==5010000:
                assert [t[a+"ConditionType"],t[a+"ConditionValue"]]==[2,820] and kind in [1,8]
                level=0
                bit=1
            elif kind==15:
                assert actor==5020000 and t[a+"ConditionValue"]==0
                level=0
            elif kind in (10,5):
                level=t[a+"ConditionValue"]
                assert t[a+"ConditionType"]==3 and levels[level]==dict(Type=49 if kind==10 else 9,Object=actor,Territory=area)
                bit=int(kind==10)
            else:
                assert actor in [z["enpcBaseId"]for z in step["targetEnpc"]]+[z["eobjId"]for z in step["targetEobj"]]
                level,=[i for i,l in levels.items()if l==dict(Type=45 if actor>=2000000 else 8,Object=actor,Territory=area)]
                if stage!=255 and (n,stage) not in [(68820,1),(68820,4),(68821,3),(68822,4)] and not(n==68820 and stage==7 and j):
                    bit=j+1
                    assert any(tab.get(x[3])==actor and ev[i+11][3]=="GetQuestBitFlag8" and ev[i+13][2]==bit for i,x in enumerate(ev[:-13]))
            if m!=level:assert levels[m]==dict(Type=51,Object=0,Territory=814 if m==7929764 else area)
            rows.append([stage,slot,kind,actor,level,m,bit,scene,area])
            generated.append("        new("+",".join(map(str,[n,*rows[-1]]))+"),")
    exp=400
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==exp and not k["rewards"]["optionalItems"] and not k["rewards"]["systemRewards"]
    fixed=k["rewards"]["items"]
    assert not fixed
    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest,Items=[]))
    plans.append(f"            {n}=>new Payout({gil},400,[],[]),\n")
assert len(proof)==3
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"shb-base/crystal-68815/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (CrystalWalkManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (ShoreVisitManaged(questId)) return Refuse("'+action+'",questId,"shorevisit-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","ShoreVisitSettlement",body.replace("PaySun","PayShoreVisit"))
patch=walking.write_patch(HERE/"shorevisit.patch","EventShoreVisit",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"shb-base/crystal-68815/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"shorevisit.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==54 and result["denied"]>480,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
