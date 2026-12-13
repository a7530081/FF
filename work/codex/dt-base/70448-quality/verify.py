from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="da6a943d"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([70448,70449,70450]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["level"]==95
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    slots={70448:[[0],[2],[5],[8],[11]],70449:[[2],[6],[10],[11],[17,18,19],[24],[27]],70450:[[0],[1,2,3],[5],[6],[7,8,9],[10],[11]]}[n]
    defs=[(int(f[7:]),tab[r[i+1][3]])for f,r in ops.items()if f.startswith("OnScene")for i,x in enumerate(r)if x[3]=="PlayCutScene"]
    assert defs=={70448:[(3,3327),(5,3328),(12,3329)],70449:[(14,3330)],70450:[]}[n]
    assert k["issuer"]["territoryId"]==(1185 if n==70448 else 1190)
    menu=[(int(f[7:]),next(z[2]for z in r[i+1:]if z[0]=='CALL')-3)for f,r in ops.items()if f.startswith("OnScene")for i,x in enumerate(r)if x[3]=='Menu']
    assert menu=={70448:[(8,3)],70449:[(28,2)],70450:[(1,3),(11,2)]}[n]
    if n==70448:assert tab["TERRITORYTYPE0"]==1190
    if n==70449:
        assert "SEQ_3" not in [x[3]for x in ev] and tab["EVENTRANGE0"]==10438092
        assert [(x[3],ev[i+3][2],ev[i+4][3])for i,x in enumerate(ev)if str(x[3]).startswith("ENEMY")]==[(f"ENEMY{j}",2,'GetQuestUI8AL')for j in range(2)]
    if n==70450:
        assert ops["GetTodoArgs"][24][2]==3
        assert [tab["ITEM0"],tab["ITEM1"]]==[2003505,2003506]
        assert [x[3]for x in ops["GetEventItems"]if x[0]=="GETTABLE"][-10:]==['SEQ_4','ITEM0','SEQ_5','ITEM0','ITEM1','SEQ_6','ITEM0','ITEM1','SEQ_FINISH','ITEM0']
        trade=ops["getNpcTradeItemInfo"]
        assert [x[3]for x in trade if x[0]=="GETTABLE" and type(x[3])==str][-4:]==['SEQ_6','ACTOR3','ITEM1','SEQ_FINISH']
        assert tab['ACTOR3']==1046969 and [trade[i+1][2]for i,x in enumerate(trade)if x[3]=='ITEM1']==[1]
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
            territory=1185 if n==70448 and stage==1 else 1190
            bit=slot if n==70450 and stage==2 else slot-6 if n==70450 and stage==5 else 0
            if bit:
                counter="GetQuestUI8AL"if stage==2 else ["GetQuestUI8BL","GetQuestUI8AL","GetQuestUI8BH"][bit-1]
                assert any(tab.get(ev[i-11][3])==actor and ev[i+2][2]==bit and ev[i-7][3]==counter for i,x in enumerate(ev)if x[3]=="GetQuestBitFlag8")
            if kind==5:
                level=tab[f"ENEMY{slot-18}"]
                m,=marker
                assert levels[level]==dict(Type=9,Object=actor,Territory=1190)
            elif kind==15:
                level=0
                m,=marker
                assert actor==5020000 and levels[m]["Type"]==51
            elif n==70449 and stage in (3,6):
                m,=marker
                level,=[i for i,v in levels.items()if v==dict(Type=8,Object=actor,Territory=1190)]
            elif n==70450 and stage==5:
                assert marker==[10438571,10438571,10438573]
                m=marker[bit-1]
                level,=[i for i,v in levels.items()if v==dict(Type=45,Object=actor,Territory=1190)]
            else:
                m,=[i for i in marker if levels[i]["Object"]==actor]
                level=m
            if stage==255:assert actor==k['receiver']['enpcBaseId']
            assert levels[m]["Territory"]==territory
            area=levels[m]["Territory"]
            rows.append([stage,slot,kind,actor,level,m,bit,scene,area])
            generated.append("        new("+",".join(map(str,[n,*rows[-1]]))+"),")
    exp=400
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==exp and not k["rewards"]["systemRewards"]
    fixed=k["rewards"]["items"]
    assert [(x["itemId"],x["count"])for x in fixed]=={70448:[(44085,2)],70449:[],70450:[]}[n]
    if fixed:assert (t["Reward[0]"],t["ItemCountReward[0]"])==(fixed[0]["itemId"],fixed[0]["count"])
    options=k["rewards"]["optionalItems"]
    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest,Plan=defs,Items=[dict(Id=o["itemId"],Count=o["count"],Hq=o["hq"])for o in options]))
    fixed=",".join("new(%d,%d,false)"%(x["itemId"],x["count"]) for x in fixed)
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},{exp},[{fixed}],[{awards}]),\n")
assert len(proof)==3
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"dt-base/gathering-orders/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (GatherOrdersProofManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (DesertItemsProofManaged(questId)) return Refuse("'+action+'",questId,"desertitemsproof-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
assert body.count("new(44085,2,false)")==1
body=body.replace("new(44085,2,false)","new(44085,2,high)").replace("int choice,bool enabled=false","int choice,bool high,bool enabled=false")
pay=walking.write_patch(HERE/"pay.patch","DesertItemsProofSettlement",body.replace("PaySun","PayDesertItemsProof"))
patch=walking.write_patch(HERE/"desertitemsproof.patch","EventDesertItemsProof",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"dt-base/gathering-orders/verified.json")["patches"]]+[HAND/"fixed-quality-15/quality.patch",guard,pay,patch]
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
    (tree/"desertitemsproof.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==180 and result["mealCount"]==30 and result["high"]==30 and result["denied"]>480,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
