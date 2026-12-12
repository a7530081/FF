from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="e1ac4ad1"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([69976,69977,69978]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["level"]==88
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    slots={69976:[[6],[7],[8],[18],[20]],69977:[[8],[17],[19],[21],[23],[34],[46]],69978:[[7],[15,16,17],[19]]}[n]
    defs=[]
    if n==69976:
        assert k['issuer']['territoryId']==958 and tab['TERRITORYTYPE0']==987
        assert [tab[f'CUT_SCENE_N_0{j}'] for j in (1,2)]==[2691,2692]
        menu=ops['OnScene00009']
        pc,=[i for i,x in enumerate(menu)if x[3]=='Menu']
        assert menu[pc+4][2]==5
    elif n==69977:
        assert tab['TERRITORYTYPE0']==956 and k['issuer']['territoryId']==962
        u,m=short.u,short.m
        src=short.read(short.h/"objective-args/sources.json")[str(n)]
        path=(m.ARCH/src["raw"]).resolve()
        assert (m.ARCH/"raw/luac").resolve() in path.parents
        raw=path.read_bytes()
        assert m.sha256(raw).hexdigest()==digest
        defs=[(f.path,x[2],x[3])for f in u.iter_protos(u.parse(raw))for x in u.instructions(f) if x[0]=="SETTABLE" and str(x[2]).startswith("PLANDEF_CUT")]
        assert defs==[('0.2',f'PLANDEF_CUT_SCENE_N_0{j}',2692+j)for j in range(1,6)]
        assert [(sc,r[i+1][3]) for sc in [36,49] for r in [ops[f'OnScene{sc:05d}']]for i,x in enumerate(r)if x[3]=='PlayCutScene']==[(36 if j==1 else 49,key)for j,(_,key,_)in enumerate(defs,1)]
    else:assert ops['GetTodoArgs'][24][2]==3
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
            territory=(987 if stage==2 else 962) if n==69976 else 956
            if n==69978 and stage in (2,255):
                m,=set(marker)
                assert levels[m]['Type']==51
                level,=[i for i,v in levels.items() if v==dict(Type=8,Object=actor,Territory=territory)]
            elif kind==15:
                m,=marker
                level=m
                assert actor==5020000 and levels[m]['Type']==51
            else:
                m,=[i for i in marker if levels[i]["Object"]==actor]
                level=m
            assert levels[m]["Territory"]==territory
            area=levels[m]["Territory"]
            rows.append([stage,slot,kind,actor,level,m,bit,scene,area])
            generated.append("        new("+",".join(map(str,[n,*rows[-1]]))+"),")
    exp=400
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==exp and not k["rewards"]["systemRewards"]
    fixed=k["rewards"]["items"]
    assert [(x["itemId"],x["count"])for x in fixed]=={69976:[],69977:[(35708,1)],69978:[]}[n]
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
for line in (WORK/"ew-base/haven-proof/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (HavenProofManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (TransitProofManaged(questId)) return Refuse("'+action+'",questId,"transitproof-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","TransitProofSettlement",body.replace("PaySun","PayTransitProof"))
patch=walking.write_patch(HERE/"transitproof.patch","EventTransitProof",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"ew-base/haven-proof/verified.json")["patches"]]+[guard,pay,patch]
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
    (tree/"transitproof.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==36 and result["denied"]>480,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
