from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="caeb74fe"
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
coords=native.rows("Level",["X","Z"])
generated=[]
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([70452,70455,70456]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["level"]==(95 if n==70452 else 96)
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    slots={70452:[[1],[2],[4],[8],[14],[18],[23]],70455:[[3],[8],[14],[23],[31]],70456:[[1],[9,10,11,12,13],[20],[26,27,28,29],[33],[36],[40],[41]]}[n]
    defs=[(int(f[7:]),tab[r[i+1][3]])for f,r in ops.items()if f.startswith("OnScene")for i,x in enumerate(r)if x[3]=="PlayCutScene"]
    assert defs=={70452:[(26,3332)],70455:[(28,3334),(28,3335),(28,3336)],70456:[(2,3337),(50,3338)]}[n]
    assert k["issuer"]["territoryId"]==(1170 if n==70456 else 1190)
    if n==70452:
        assert [int(f[7:]) for f,r in ops.items()if f.startswith("OnScene")for i,x in enumerate(r)if x[3]=="Menu" and next(z[2]for z in r[i+1:]if z[0]=="CALL")==5]==[8,13,20,25]
        assert [tab["EVENTRANGE"+str(j)]for j in range(4)]==[10875925,10875926,10439782,10875927]
        assert not any(x[3] in ("SEQ_1","SEQ_2") for x in ev)
    if n==70455:assert tab["TERRITORYTYPE0"]==1170
    if n==70456:
        assert tab["TERRITORYTYPE0"]==1170 and "SEQ_7" not in [x[3]for x in ev]
        assert [ops["GetTodoArgs"][i][2] for i in (24,40)]==[5,4]
        assert [tab[f"ACTOR{j}"] for j in range(9,14)]==list(range(1047019,1047024))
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
            territory=(1190 if n==70452 or n==70455 and stage<4 else 1170 if n==70455 or stage==1 else 1185)
            bit=slot-8 if n==70456 and stage==2 else slot-25 if n==70456 and stage==4 else 0
            if bit:
                flags=[ev[i+2][2] for i,x in enumerate(ev) if x[3]=="GetQuestBitFlag8" and tab.get(ev[i-11][3])==actor and ev[i-7][3]=="GetQuestUI8AL"]
                assert flags==([] if stage==2 and bit in (1,3) else [bit])
            if n==70456 and stage in (2,6):
                assert marker==([10449814,10449814,10449816,10449814,10449816] if stage==2 else [10480914])
                assert all(levels[i]["Territory"]==territory and levels[i]["Object"]==0 for i in marker)
                m=marker[bit-1] if stage==2 else marker[0]
                level,=[i for i,v in levels.items()if v==dict(Type=8,Object=actor,Territory=1185)]
                assert m==min(set(marker),key=lambda j:sum((coords[level][a]-coords[j][a])**2 for a in ("X","Z")))
            elif kind==15:
                level=0
                m,=marker
                assert actor==5020000 and levels[m]["Type"]==51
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
    assert [(x["itemId"],x["count"])for x in fixed]=={70452:[(44102,2)],70455:[(43508,1)],70456:[(43510,1)]}[n]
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
for line in (WORK/"dt-base/desert-items/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (DesertItemsProofManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (TrailGroupsProofManaged(questId)) return Refuse("'+action+'",questId,"trailgroupsproof-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
assert body.count("new(44102,2,false)")==1
body=body.replace("new(44102,2,false)","new(44102,2,high)").replace("int choice,bool enabled=false","int choice,bool high,bool enabled=false")
pay=walking.write_patch(HERE/"pay.patch","TrailGroupsProofSettlement",body.replace("PaySun","PayTrailGroupsProof"))
patch=walking.write_patch(HERE/"trailgroupsproof.patch","EventTrailGroupsProof",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"dt-base/desert-items/verified.json")["patches"]]+[HAND/"fixed-quality-15/quality.patch",guard,pay,patch]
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
    (tree/"trailgroupsproof.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==512 and result["mealCount"]==16 and result["high"]==16 and result["denied"]>480,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
