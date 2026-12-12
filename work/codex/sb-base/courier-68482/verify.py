from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="aea32d93"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([68482,68056,68058]):
    assert not k["enabled"] and k["requirements"]["previous"]==[{68482:68055,68056:68482,68058:68483}[n]] and k["level"]==67
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    def calls(scene,key):return [x[3]for x in ops[f"OnScene{scene:05d}"]].count(key)
    trades=[int(f[7:]) for f,r in ops.items() if f.startswith("OnScene") and any(x[3]=="NpcTrade" for x in r)]
    assert sorted(trades)=={68482:[3,5,7,13,20],68056:[],68058:[42]}[n]
    if trades:
        info=ops["getNpcTradeItemInfo"]
        assert [(tab[info[i-4][3]],tab[x[3]],info[i+1][2])for i,x in enumerate(info) if str(x[3]).startswith('ITEM')]==(
          [(1020222,2002379,1),(1020221,2002379,1),(1020223,2002379,1),(1023084,2002174,1),(1020519,2002175,1)] if n==68482 else [(1020239,2002178,1)])
        bag=ops["GetEventItems"]
        assert [(tab[x[3]],bag[i+1][3][-2:])for i,x in enumerate(bag) if str(x[3]).startswith('ITEM')]==(
          [(2002379,"BH"),(2002174,"CH"),(2002379,"CL"),(2002174,"BH"),(2002175,"BL"),(2002175,"BH")] if n==68482 else [(2002178,"BH")]*2)
    if n==68482:
        assert [calls(i,"CancelEventScene")for i in [4,6,8]]==[0,1,1]
        assert [t[f"QuestListenerParams[{i}].Listener"] for i in [11,12,13]]==[1020221,1020222,1020223]
        for i,label in [(3,"MANC"),(5,"MANA"),(7,"MANB"),(17,"MANA"),(18,"MANC"),(19,"MANB")]:
            assert any(label+"02946" in str(x[3]) for x in ops[f"OnScene{i:05d}"])
        assert [ev[i][2]for i in [51,72,93]]==[1,2,3]
        assert [ev[i][3]for i in [42,63,84]]==["GetQuestUI8BL","GetQuestUI8AL","GetQuestUI8BH"]
    if n==68056:
        assert [ev[i][2] for i in [282,295]]==[2,2] and ops["GetTodoArgs"][56][2]==2
        assert tab["EVENTACTION0"]==50 and tab["NCUT_EVENT_05010"]==1493 and calls(38,"PlayCutScene")==1
        menu=ops["OnScene00017"]
        idx,=[i for i,x in enumerate(menu) if x[3]=="Menu"]
        assert all("_A1_" in menu[idx+j][3] for j in (2,3))
        assert [tab[ev[i][3]]for i in [80,122,266,279,292]]==[2007923,2007924,6869459,6848182,6869167]
    if n==68058:
        assert tab["EVENTACTION0"]==1 and ev[269][3]=="EOBJECT0"
        assert any(x[3]=="GetQuestUI8AH" for x in ops["GetTodoArgs"])
    for step in k["steps"][1:]:
        stage=step["seq"]
        scene=0
        if stage==255:
            scene,=[int(f[7:]) for f,r in ops.items()if f.startswith("OnScene") and any(x[3]=="QuestReward" for x in r)]
            code=ops[f"OnScene{scene:05d}"]
            pc,=[i for i,x in enumerate(code) if x[3]=="QuestReward"]
            assert code[pc+6][3]=="QuestCompleted"

        marker=step["areaRows"][0]["rows"]
        area=628 if n==68482 and stage==1 else 639 if n==68482 and stage==2 else 614
        def add(slot,kind,actor,level,m,bit):
            a=f"QuestListenerParams[{slot}]."
            assert [t[a+f]for f in ["ActorSpawnSeq","Listener","QuestUInt8A"]]==[stage,actor,kind]
            if kind in [5,10]:assert t[a+"ConditionType"]==3 and t[a+"ConditionValue"]==level
            typ=45 if kind==1 and actor>=2000000 else {1:8,5:9,10:49}[kind]
            assert levels[level]==dict(Type=typ,Object=actor,Territory=area)
            if m!=level:assert levels[m]==dict(Type=51,Object=0,Territory=area)
            rows.append([stage,slot,kind,actor,level,m,bit,scene,area])
            generated.append("        new("+",".join(map(str,[n,*rows[-1]]))+"),")
        if n==68056 and stage==6:
            add(24,10,5000000,tab["EVENTRANGE0"],marker[0],0)
            for i in range(2):add(25+i,5,7561,tab[f"ENEMY{i}"],marker[0],0)
            continue
        targets=step["targetEnpc"]+step["targetEobj"]
        assert len(targets)==len(marker)==(3 if n in [68482,68058] and stage==1 else 1)
        for j,z in enumerate(targets):
            actor=z.get("enpcBaseId",z.get("eobjId"))
            level=z["levelRow"]
            if not level:level,=[i for i,l in levels.items() if l==dict(Type=45 if actor>=2000000 else 8,Object=actor,Territory=area)]
            slot,=[i for i in range(64)if t.get(f"QuestListenerParams[{i}].Listener")==actor and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
            bit=0 if stage==255 or n==68058 and stage==1 else j+1
            if bit:
                assert any(tab.get(x[3])==actor and ev[i+11][3]=="GetQuestBitFlag8" and ev[i+13][2]==bit for i,x in enumerate(ev[:-13]))
            add(slot,1,actor,level,marker[j],bit)
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==400 and (n==68056 or not k["rewards"]["items"]) and not k["rewards"]["systemRewards"]
    options=k["rewards"]["optionalItems"]
    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest,Items=[dict(Id=o["itemId"],Count=o["count"],Hq=o["hq"])for o in options]))
    fixed=""
    if n==68056:
        item,=k["rewards"]["items"]
        assert item["itemId"]==t["Reward[0]"]==20001 and item["count"]==t["ItemCountReward[0]"]==3
        fixed="new(20001,3,false)"
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},400,[{fixed}],[{awards}]),\n")
assert len(proof)==3
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"sb-base/basin-rescue/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (BasinManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (PortFlowManaged(questId)) return Refuse("'+action+'",questId,"portflow-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","PortFlowSettlement",body.replace("PaySun","PayPortFlow"))
patch=walking.write_patch(HERE/"portflow.patch","EventPortFlow",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"sb-base/basin-rescue/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"portflow.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==18 and result["denied"]>950,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
