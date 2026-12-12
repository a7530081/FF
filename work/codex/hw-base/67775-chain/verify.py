from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="044b8a43"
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
sys.path.insert(0,str(WORK/"systems/solo-round2"))
import native
levels=native.rows("Level",["Type","Object","Territory"])
import subprocess,difflib
(n,t,k,line,ref,ops,tab,seqs,digest),=short.sources([67775])
assert k["requirements"]["previous"]==[67774] and not k["enabled"] and k["level"]==60
assert k["issuer"]["enpcBaseId"]==1015978 and k["receiver"]["enpcBaseId"]==1016588
assert [s["type"]for s in k["steps"]]==["accept","talk","unresolved","unresolved","talk","report"]
for slot,stage,target,place in [(1,1,1016587,6185317),(11,2,1016587,6185317),(22,3,5020000,10200248),(23,4,1016072,6197373),(32,255,1016588,6185318)]:
    assert t[f"QuestListenerParams[{slot}].Listener"]==target and t[f"QuestListenerParams[{slot}].ActorSpawnSeq"]==stage
    assert levels[place]==dict(Type=51 if stage==3 else 8,Object=0 if stage==3 else target,Territory=155)
assert [(int(f[7:]),tab[r[i+1][3]])for f,r in ops.items()if f.startswith('OnScene')for i,x in enumerate(r)if x[3]=="PlayCutScene"]==[(14,1150),(25,1151),(25,1169)]
assert ops["OnScene00035"][36][3]=="QuestReward" and ops["OnScene00035"][42][3]=="QuestCompleted"
assert t["EmoteReward"]==122 and native.rows("Emote",["UnlockLink"],{122})[122]["UnlockLink"]==306
assert t["GilReward"]==2793 and t["ExpFactor"]==20
opts=k["rewards"]["optionalItems"]
assert [(x["itemId"],x["count"],x["hq"]) for x in opts]==[(14392,1,False),(14395,1,False),(14397,1,False),(14398,1,False),(5825,4,False)]
for i,x in enumerate(opts):
    assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
bundle=json.loads(subprocess.check_output([sys.executable,"-B","-X","utf8",str(HAND/"reward-row-replay/verify.py"),"--project"],cwd=WORK.parents[1]))
supp=[x for x in bundle[0] if x["id"] in {a["itemId"]for a in opts[:4]}]
assert len(supp)==4 and all(x["name"]==next(a["name"] for a in opts if a["itemId"]==x["id"]) for x in supp)
plans=["            67775=>new Payout(2793,20,[],[new(14392,1,false),new(14395,1,false),new(14397,1,false),new(14398,1,false),new(5825,4,false)]),\n"]
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"hw-base/67151-layout/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (TrailReportManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (ReturnChainManaged(questId)) return Refuse("'+action+'",questId,"returnchain-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","ReturnChainSettlement",body.replace("PaySun","PayReturnChain"))
patch=walking.write_patch(HERE/"returnchain.patch","EventReturnChain",(HERE/"Rule.cs.in").read_text(encoding="utf8"))
stack=[WORK/p for p in read(WORK/"hw-base/67151-layout/verified.json")["patches"]]+[guard,pay,patch]
progress="src/Reimagined.Runs/ClientQuests.cs"
before=subprocess.check_output(["git","show",BASE+":"+progress],cwd=WORK).decode().replace("\r\n","\n")
anchor="    public SortedSet<long>? Credited { get; set; }"
assert before.count(anchor)==1
after=before.replace(anchor,anchor+'\n    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]\n    public BattleTransition.Event? ReturnChainWin { get; set; }')
save=HERE/"victory.patch"
save.write_bytes(("diff --git a/"+progress+" b/"+progress+"\n"+"".join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),"a/"+progress,"b/"+progress,n=2))).replace("\n \n","\n\n").encode())
stack.extend([HAND/"battle-transitions/battle-transition.patch",WORK/"hw-base/late-returns/returns.patch",WORK/"hw-base/emote-proof/derived.patch",save])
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
    cat=read(tree/"data/original-client/items/items.json")
    assert not {x["id"]for x in supp}&{x["id"]for x in cat["rows"]}
    cat["rows"].extend(supp)
    cat.pop("source",None)
    (tree/"supplemented.json").write_bytes(json.dumps(cat).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==6 and result["blocked"]==4 and result["denied"]>100,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,quest=67775,supplement=[x for x in bundle[1] if x["id"]==67775],digest=digest,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
