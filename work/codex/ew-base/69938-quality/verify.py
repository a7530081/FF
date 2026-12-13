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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([69938,69939,69940]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["level"]==84
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    slots={69938:[[4],[10],[13],[16],[19]],69939:[[4],[9],[11],[14],[17],[18],[19]],
           69940:[[0],[1],[3],[4],[6],[11],[16],[21],[26],[30]]}[n]
    for scene,count in {69938:[(12,5),(23,3)],69939:[(11,3),(14,3)],69940:[(3,3)]}[n]:
        code=ops[f'OnScene{scene:05d}']
        i,=[j for j,x in enumerate(code)if x[3]=='Menu']
        assert all('_A' in code[i+j][3]for j in range(2,count+2))
        assert code[i+count+2][0]=='CALL' and code[i+count+2][2]==count+3
    if n==69938:
        assert [tab[k1] for k1 in ('ITEM0','ACTOR9','ACTOR10','EVENTRANGE0')]==[2003236,1038912,5010000,8949675]
        tr=ops['getNpcTradeItemInfo']
        i,=[j for j,x in enumerate(tr)if x[3]=='ITEM0']
        assert tr[i-4][3]=='ACTOR9' and tr[i+1][2]==1
        use=ops['IsEventItemUsable']
        assert [use[i][3]for i in (9,12,15,18)]==['SEQ_4','ACTOR10','ITEM0','GetQuestBitFlag8'] and use[20][2]==1
    elif n==69939:
        assert tab['CUT_SCENE_N_01']==2649
        assert [tab['ACTOR10'],tab['ACTOR5']]==[1038924,1038919]
    else:assert tab['EMOTE0']==37 and tab['EVENTRANGE1']==9040757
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
            if kind in (8,10):
                m,=[i for i in marker if levels[i]["Type"]==51]
                if kind==10:
                    level=field(slot,'ConditionValue')
                    assert field(slot+3,'ConditionValue')==9040757 and level==tab[f"EVENTRANGE{[0,2,3,4,5][stage-5]}"]
                else:
                    level=tab['EVENTRANGE0']
                    bit=1
                assert levels[level]==dict(Type=49,Territory=959,Object=5000000)
            else:
                assert kind in (1,2)
                m,=[i for i in marker if levels[i]["Object"]==actor]
                level=m
                assert levels[m]["Type"] in (8,45)
            assert levels[m]['Territory']==959
            area=levels[m]["Territory"]
            rows.append([stage,slot,kind,actor,level,m,bit,scene,area])
            generated.append("        new("+",".join(map(str,[n,*rows[-1]]))+"),")
    exp=400
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==exp and not k["rewards"]["systemRewards"]
    fixed=k["rewards"]["items"]
    assert [(x["itemId"],x["count"])for x in fixed]=={69938:[(27854,2)],69939:[(35690,1)],69940:[]}[n]
    if fixed:assert (t["Reward[0]"],t["ItemCountReward[0]"])==(fixed[0]["itemId"],fixed[0]["count"])
    options=k["rewards"]["optionalItems"]
    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest,Items=[dict(Id=o["itemId"],Count=o["count"],Hq=o["hq"])for o in options]))
    fixed=",".join("new(%d,%d,false)"%(x["itemId"],x["count"]) for x in fixed)
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},{exp},[{fixed}],[{awards}]),\n")
assert len(proof)==3
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"ew-base/outpost-proof/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (OutpostProofManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (TrailEvidenceManaged(questId)) return Refuse("'+action+'",questId,"trailevidence-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
assert body.count("new(27854,2,false)")==1
body=body.replace("new(27854,2,false)","new(27854,2,high)").replace("int choice,bool enabled=false","int choice,bool high,bool enabled=false")
pay=walking.write_patch(HERE/"pay.patch","TrailEvidenceSettlement",body.replace("PaySun","PayTrailEvidence"))
patch=walking.write_patch(HERE/"trailevidence.patch","EventTrailEvidence",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"ew-base/outpost-proof/verified.json")["patches"]]+[HAND/"fixed-quality-15/quality.patch",guard,pay,patch]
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
    (tree/"trailevidence.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==90 and result["mealCount"]==15 and result["denied"]>480,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
