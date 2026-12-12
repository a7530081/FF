from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="05533441"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([70421,70422,70425]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["level"]==(93 if n==70425 else 92)
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    slots={70421:[[1],[4],[7,8,9],[15],[21,22,23],[29],[35,36,37],[43],[49]],70422:[[0],[2,3,4,5],[11],[12],[18,19,20],[29,30,31],[36]],70425:[[4],[8],[13],[18],[24]]}[n]
    defs=[(int(f[7:]),tab[r[i+1][3]])for f,r in ops.items()if f.startswith('OnScene')for i,x in enumerate(r)if x[3]=='PlayCutScene']
    assert defs=={70421:[],70422:[(39,3296),(41,3296)],70425:[(21,3299)]}[n]
    assert k["issuer"]["territoryId"]==1188
    if n==70421:
        assert tab["EMOTE0"]==48 and not any(x[3]=='EMOTE0' for r in ops.values() for x in r)
    elif n==70422:
        assert 'SEQ_3' not in [x[3]for x in ev]
        assert [(x[3],ev[i+3][2],ev[i+4][3])for i,x in enumerate(ev)if str(x[3]).startswith("ENEMY")]==[(f"ENEMY{j}",3,"GetQuestUI8AL")for j in range(3)]
    else:
        r=ops['OnScene00015']
        assert [r[i+4][2] for i,x in enumerate(r)if x[3]=='Menu']==[5]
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
            territory=1187 if n==70425 and stage!=1 else 1188
            bit=0
            if n==70421 and stage in (3,5,7):bit=slot-{3:6,5:20,7:34}[stage]
            if n==70422 and stage in (5,6):bit=slot-(17 if stage==5 else 28)
            if n==70421 and stage in (4,6,8):
                assert field(slot+1,'Listener')==actor and field(slot+1,'QuestUInt8A')==2
            if kind==5:
                level=tab[f"ENEMY{slot-3}"]
                m,=marker
                assert levels[level]==dict(Type=9,Object=actor,Territory=1188)
            elif kind==10:
                level=tab[f"EVENTRANGE{(stage-3)//2 if n==70421 else {2:0,5:1,6:2}[stage]}"]
                assert levels[level]==dict(Type=49,Object=actor,Territory=1188)
                m=level if level in marker else 10276729
                assert m in marker
            elif n==70422 and slot in (20,31):
                level,=[i for i,v in levels.items()if v==dict(Type=45,Object=actor,Territory=1188)]
                m=10276678 if slot==20 else 10276736
                assert m in marker
            else:
                m,=[i for i in marker if levels[i]["Object"]==actor]
                level=m
            if bit:
                effect=(stage-3)//2 if n==70421 else (stage-5)*2+int(bit!=3)
                matches=[i for i,x in enumerate(ev)if x[3]=='GetQuestBitFlag8' and ev[i-18][0]=='GETTABLE' and tab.get(ev[i-18][3])==(level if kind==10 else actor) and ev[i-14][3]==f'EFFECT{effect}' and ev[i+2][2]==bit]
                pc,=matches
                assert ev[pc-7][3]==['GetQuestUI8BL','GetQuestUI8AL','GetQuestUI8BH'][bit-1]
            if stage==255:assert actor==k['receiver']['enpcBaseId']
            assert levels[m]["Territory"]==territory
            area=levels[m]["Territory"]
            rows.append([stage,slot,kind,actor,level,m,bit,scene,area])
            generated.append("        new("+",".join(map(str,[n,*rows[-1]]))+"),")
    exp=400
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==exp and not k["rewards"]["systemRewards"]
    fixed=k["rewards"]["items"]
    assert [(x["itemId"],x["count"])for x in fixed]=={70421:[(43487,1)],70422:[],70425:[]}[n]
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
for line in (WORK/"dt-base/route-join/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (RouteJoinProofManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (GestureRouteProofManaged(questId)) return Refuse("'+action+'",questId,"gesturerouteproof-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","GestureRouteProofSettlement",body.replace("PaySun","PayGestureRouteProof"))
patch=walking.write_patch(HERE/"gesturerouteproof.patch","EventGestureRouteProof",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"dt-base/route-join/verified.json")["patches"]]+[guard,pay,patch]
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
    (tree/"gesturerouteproof.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==90 and result["high"]==0 and result["denied"]>480,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
