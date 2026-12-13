from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="6b6cde21"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([69901,69903,69904]):
    assert not k["enabled"] and k["requirements"]["previous"]==[69894 if n==69904 else n-1] and k["level"]==80
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    slots={69901:[[3],[7],[11],[20]],69903:[[4],[6],[8],[15],[17]],
           69904:[[2],[3],[8],[10],[22],[33],[43]]}[n]
    if n==69904:
        assert (tab["CUTSCENE0"],tab["CUTSCENE1"],tab["ITEM0"])==(2605,2606,2003180)
        assert tab["EMOTE0"]==25 and tab["ACTOR10"]==1038598 and tab["ACTOR9"]==1038597
        trade=ops["getNpcTradeItemInfo"]
        assert [x[3]for x in trade if x[3] in ("ACTOR10","ACTOR9","ITEM0")]==["ACTOR10","ITEM0","ACTOR9","ITEM0"]
        assert trade[35][2]==trade[61][2]==1
        menu=ops["OnScene00050"]
        pc,=[i for i,x in enumerate(menu)if x[3]=="Menu"]
        assert all("_A2_" in menu[pc+i][3]for i in (2,3,4)) and menu[pc+5][0]=="CALL"
        assert t["Reward[0]"]==36039 and t["ItemCountReward[0]"]==2
        assert all(t[f"QuestListenerParams[{start+i}].ConditionValue"]==tab[f"EVENTRANGE{i}"]for start in (14,26,36,46)for i in range(7))
    else:
        assert tab["CUT_SCENE_N_01"]==(2601 if n==69901 else 2604)
        if n==69901:
            assert [ev[i][3]for i in (140,168,196)]==["EOBJECT0","EVENTRANGE1","EVENTRANGE2"]
            assert [ev[i][2]for i in (160,188,216)]==[1,2,3]
            assert tab["EOBJECT0"]==2011844 and not any(v["Object"]==2011844 for v in levels.values())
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
            if kind==15:
                m,=[i for i in marker if levels[i]["Type"]==51]
                level=m
                assert tab["TERRITORYTYPE0"]==levels[m]["Territory"]==957
            elif n==69904 and stage==4:
                m=8949704
                assert m in marker and levels[m]["Type"]==51
                level=8929447
                assert levels[level]==dict(Type=8,Territory=957,Object=actor)
            elif n==69901 and stage==3:
                assert actor==2011844 and {8912037,9033405}<=set(marker)
                level=m=0
            else:
                assert kind in (1,2)
                m,=[i for i in marker if levels[i]["Object"]==actor]
                level=m
                assert levels[m]["Type"] in (8,45)
            area=levels[m]["Territory"] if m else 956
            rows.append([stage,slot,kind,actor,level,m,bit,scene,area])
            generated.append("        new("+",".join(map(str,[n,*rows[-1]]))+"),")
    exp=400
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==exp and not k["rewards"]["systemRewards"]
    fixed=k["rewards"]["items"]
    assert [(x["itemId"],x["count"])for x in fixed]==([(36039,2)]if n==69904 else [])
    options=k["rewards"]["optionalItems"]
    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest,Items=[dict(Id=o["itemId"],Count=o["count"],Hq=o["hq"])for o in options]))
    fixed="new(36039,2,false)" if fixed else ""
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},{exp},[{fixed}],[{awards}]),\n")
assert len(proof)==3
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"ew-base/field-proof/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (FieldEvidenceManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (ForkEvidenceManaged(questId)) return Refuse("'+action+'",questId,"forkevidence-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
assert body.count("new(36039,2,false)")==1
body=body.replace("new(36039,2,false)","new(36039,2,high)").replace("int choice,bool enabled=false","int choice,bool high,bool enabled=false")
pay=walking.write_patch(HERE/"pay.patch","ForkEvidenceSettlement",body.replace("PaySun","PayForkEvidence"))
patch=walking.write_patch(HERE/"forkevidence.patch","EventForkEvidence",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"ew-base/field-proof/verified.json")["patches"]]+[HAND/"fixed-quality-15/quality.patch",guard,pay,patch]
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
    (tree/"forkevidence.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==10 and result["mealCount"]==3 and result["denied"]>215,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
