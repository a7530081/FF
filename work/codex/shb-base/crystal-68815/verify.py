from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="153e27ea"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([68815,68816,68817,68818]):
    assert not k["enabled"] and k["requirements"]["previous"]==[68721 if n==68815 else n-1] and k["level"]==70
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    movies={int(f[7:]):[tab[r[i+1][3]]for i,x in enumerate(r) if x[3]=="PlayCutScene"]for f,r in ops.items()if f.startswith("OnScene") and any(x[3]=="PlayCutScene"for x in r)}
    assert movies=={68815:{15:[1943,1954],20:[1956],26:[1957]},68816:{},68817:{4:[1958],9:[1959],17:[1960],20:[1961]},68818:{6:[1962]}}[n]
    if n==68815:
        assert [tab[f"TERRITORYTYPE{i}"] for i in range(3)]==[842,877,819]
        assert ev[98][3]==ev[215][3]=="BASE_ID_TERRITORY_TYPE" and tab[ev[143][3]]==7931870
    if n==68816:
        assert ev[38][3]=="AETHERYTE0" and tab["AETHERYTE0"]==133
        assert [tab[ev[i][3]]for i in (74,80,101)]==[1027232,1027226,1027224] and ev[93][2]==2
        assert [ops["GetTodoArgs"][i][3][-2:]for i in (21,29,37)]==["BL","AL","BH"]
        bag=ops["GetEventItems"]
        assert [bag[i][3][-2:]for i in (20,25,30,41,46,51)]==["CH","CL","DH","BH","BL","CH"]
        assert ops["OnScene00014"][43][3]=="NpcTrade" and ops["OnScene00010"][359][3]=="Menu"
    if n in (68816,68818):
        info=ops["getNpcTradeItemInfo"]
        assert [(tab[x[3]],info[i+1][2])for i,x in enumerate(info)if str(x[3]).startswith("ITEM")]==([(2002527,1),(2002528,1),(2002529,1)] if n==68816 else [(2002699,1)])
    if n==68818:
        r=ops["OnScene00003"]
        assert r[51][3]==r[58][3]=="Menu" and r[57][0]=="JMP" and r[57][2]==64
        assert ev[38][3]=="BASE_ID_TERRITORY_TYPE" and tab["TERRITORYTYPE0"]==814
        assert ops["OnScene00002"][39][3]=="NpcTrade"
    else:assert sum(x[3]=="Menu"for x in ops["OnScene00001"])==1
    for step in k["steps"][1:]:
        stage=step["seq"]
        scene=0
        if stage==255:
            scene,=[int(f[7:]) for f,r in ops.items()if f.startswith("OnScene") and any(x[3]=="QuestReward" for x in r)]
            code=ops[f"OnScene{scene:05d}"]
            pc,=[i for i,x in enumerate(code) if x[3]=="QuestReward"]
            assert code[pc+6][3]=="QuestCompleted"

        marker=[i for ar in step["areaRows"]for i in ar["rows"]]
        area={68815:[156,842,877,877,819,819],68816:[819]*3,68817:[819]*5+[844],68818:[819,819,814,814]}[n][-1 if stage==255 else stage-1]
        def add(slot,kind,actor,level,m,bit):
            a=f"QuestListenerParams[{slot}]."
            assert [t[a+f]for f in ["ActorSpawnSeq","Listener","QuestUInt8A"]]==[stage,actor,kind]
            if kind in [5,10]:assert t[a+"ConditionType"]==3 and t[a+"ConditionValue"]==level
            typ=45 if kind==1 and actor>=2000000 else {1:8,15:51,5:9,10:49}[kind]
            if level:assert levels[level]==dict(Type=typ,Object=actor,Territory=area)
            if m!=level:assert levels[m]==dict(Type=51,Object=0,Territory=819 if m==8037111 else area)
            rows.append([stage,slot,kind,actor,level,m,bit,scene,area])
            generated.append("        new("+",".join(map(str,[n,*rows[-1]]))+"),")
        if n==68815 and stage in [3,5] or n==68818 and stage==3:
            add({(68815,3):13,(68815,5):24,(68818,3):3}[n,stage],15,5020000,0,marker[0],0)
        elif (n,stage)==(68815,4):
            add(18,10,5000000,7931870,marker[0],1)
        elif (n,stage)==(68816,1):
            add(1,1,133,0,marker[0],1)
        else:
            for j,m in enumerate(marker):
                if n==68818 and stage==255 and j:continue
                actor=levels[m]["Object"]
                assert actor in [z["enpcBaseId"]for z in step["targetEnpc"]]
                slot,=[i for i in range(64)if t.get(f"QuestListenerParams[{i}].Listener")==actor and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
                bit=0 if stage==255 or stage==1 and n in [68815,68818] else (2 if j==1 else 0) if n==68816 and stage==2 else 1
                add(slot,1,actor,m,m,bit)
    exp=400
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==exp and not k["rewards"]["optionalItems"] and not k["rewards"]["systemRewards"]
    fixed=k["rewards"]["items"]
    assert [x["itemId"]for x in fixed]=={68815:[27903,26824],68816:[26826],68817:[26828],68818:[]}[n]
    assert all(x["itemId"]==t[f"Reward[{i}]"] and x["count"]==t[f"ItemCountReward[{i}]"]==1 for i,x in enumerate(fixed))
    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest,Items=[x["itemId"]for x in fixed]))
    awards=",".join("new(%d,1,false)"%x["itemId"]for x in fixed)
    plans.append(f"            {n}=>new Payout({gil},400,[{awards}],[]),\n")
assert len(proof)==4
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"sb-base/council-68718/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (CouncilVisitManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (CrystalWalkManaged(questId)) return Refuse("'+action+'",questId,"crystalwalk-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","CrystalWalkSettlement",body.replace("PaySun","PayCrystalWalk"))
patch=walking.write_patch(HERE/"crystalwalk.patch","EventCrystalWalk",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"sb-base/council-68718/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"crystalwalk.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==48 and result["denied"]>480,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
