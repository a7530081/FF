from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="a37ecd62"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([70410,70411,70412]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["level"]==90
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    slots={70410:[[4],[9],[12,13,14,15,16],[19]],70411:[[1],[3,4,5],[8],[13],[17],[20,21,22,23,24,25],[31],[36]],70412:[[2],[6],[13],[20],[28]]}[n]
    defs=[(int(f[7:]),tab[r[i+1][3]])for f,r in ops.items()if f.startswith('OnScene')for i,x in enumerate(r)if x[3]=='PlayCutScene']
    assert defs==([(9,3282),(24,3283)] if n==70412 else [])
    assert k['issuer']['territoryId']==1187
    trade=ops["getNpcTradeItemInfo"]
    assert [(tab[x[3]],trade[i+1][2])for i,x in enumerate(trade)if str(x[3]).startswith('ITEM')]=={70410:[(2003480,1),(2003481,5)],70411:[(2003482,1)],70412:[(2003486,1)]}[n]
    if n==70410:
        assert ops['GetTodoArgs'][32][2]==5
        assert not any(v['Object']==2013587 for v in levels.values())
    elif n==70411:
        assert [ops['GetTodoArgs'][i][2]for i in (24,56)]==[3,3]
        assert [(x[3],ev[i+3][2],ev[i+4][3])for i,x in enumerate(ev)if str(x[3]).startswith('ENEMY')]==[(f"ENEMY{j}",1,"GetQuest"+c)for j,c in enumerate(["UI8BL","UI8AL","UI8BH"])]
    def field(i,key):return t[f"QuestListenerParams[{i}].{key}"]
    assert len(slots)==len(k["steps"])-1
    for step in k["steps"][1:]:
        stage=step["seq"]
        scene=0
        if stage==255 and n==70410:
            scene=30
            code=ops["OnScene00030"]
            assert code[1540:1550]==[('LOADK',21,'QuestReward',0),('SELF',19,0,21),('MOVE',21,2,0),('MOVE',22,1,0),('CALL',19,4,3),('TEST',19,0,0),('JMP',0,1606,0),('LOADK',23,'QuestCompleted',0),('SELF',21,0,23),('CALL',21,2,1)]
        elif stage==255:
            scene,=[int(f[7:]) for f,r in ops.items()if f.startswith("OnScene") and any(x[3]=="QuestReward" for x in r)]
            code=ops[f"OnScene{scene:05d}"]
            pc,=[i for i,x in enumerate(code) if x[3]=="QuestReward"]
            assert code[pc+6][3]=="QuestCompleted"

        marker=[i for ar in step["areaRows"]for i in ar["rows"]]
        for slot in slots.pop(0):
            actor=field(slot,"Listener")
            kind=field(slot,"QuestUInt8A")
            assert field(slot,"ActorSpawnSeq")==stage
            bit=slot-11 if n==70410 and stage==3 else slot-2 if n==70411 and stage==2 else 0
            territory=1187
            if bit:
                r=ops["IsAnnounce"]
                counter=(['UI8CL','UI8AL','UI8BH','UI8BL','UI8CH']if n==70410 else ['UI8BL','UI8AL','UI8BH'])[bit-1]
                assert any(tab.get(r[i-11][3])==actor and r[i+2][2]==bit and r[i-7][3]=="GetQuest"+counter for i,x in enumerate(r)if x[3]=="GetQuestBitFlag8")
            if n==70410 and stage==3:
                assert marker==[10269299]*3+[10269337]*2 and actor==2013586+bit
                m=marker[bit-1]
                level=[0,10269237,10269239,10269245,10269246][bit-1]
                if level:assert levels[level]==dict(Type=45,Object=actor,Territory=1187)
            elif kind==5:
                pair=(slot-21)//2
                level=tab[f'ENEMY{pair}']
                assert level==10270243+pair and levels[level]==dict(Type=9,Object=17691,Territory=1187)
                m,=[i for i in marker if levels[i]['Object']==field(slot-1,"Listener")]
            else:
                m,=[i for i in marker if levels[i]["Object"]==actor]
                level=m
            if n==70412 and stage==4:assert field(21,"Listener")==actor and field(21,"QuestUInt8A")==2
            if stage==255:assert actor==k['receiver']['enpcBaseId']
            assert levels[m]["Territory"]==territory
            area=levels[m]["Territory"]
            rows.append([stage,slot,kind,actor,level,m,bit,scene,area])
            generated.append("        new("+",".join(map(str,[n,*rows[-1]]))+"),")
    exp=400
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==exp and not k["rewards"]["systemRewards"]
    fixed=k["rewards"]["items"]
    assert [(x["itemId"],x["count"])for x in fixed]=={70410:[],70411:[],70412:[]}[n]
    if fixed:assert (t["Reward[0]"],t["ItemCountReward[0]"])==(fixed[0]["itemId"],1)
    options=k["rewards"]["optionalItems"]
    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest,Plan=defs,Items=[dict(Id=o["itemId"],Count=o["count"],Hq=o["hq"])for o in options]))
    fixed=",".join("new(%d,1,false)"%x["itemId"] for x in fixed)
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},{exp},[{fixed}],[{awards}]),\n")
assert len(proof)==3
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"dt-base/encounter-route/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (EncounterRouteProofManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (TradeChainProofManaged(questId)) return Refuse("'+action+'",questId,"tradechainproof-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","TradeChainProofSettlement",body.replace("PaySun","PayTradeChainProof"))
patch=walking.write_patch(HERE/"tradechainproof.patch","EventTradeChainProof",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"dt-base/encounter-route/verified.json")["patches"]]+[guard,pay,patch]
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
    (tree/"tradechainproof.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==360 and result["high"]==0 and result["denied"]>480,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
