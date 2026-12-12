from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="c1986111"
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
def check(i,obj,kind):
    assert levels[i]==dict(Type=kind,Object=obj,Territory=398)
check(5856627,1012639,8)
check(5864411,1013192,8)
check(5864410,5000000,49)
check(5856631,0,51)
check(5856306,2005489,45)
assert not any(l["Object"]==2006423 for l in levels.values())
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([67151]):
    assert k["requirements"]["previous"]==[67150] and not k["enabled"]
    assert [x["type"]for x in k["steps"]]==["accept","unresolved","talk","unresolved","report"]
    ev=ops["IsAcceptEvent"]
    for pc,name,slot,obj in [(44,"ACTOR3",2,1012639),(136,"EVENTRANGE0",12,5000000)]:
        assert ev[pc][3]==name and ev[pc+3][3]=="GetQuestBitFlag8" and ev[pc+5][2]==1
        assert t[f"QuestListenerParams[{slot}].Listener"]==obj
    assert tab["EVENTRANGE0"]==5864410 and tab["EOBJECT2"]==2006423
    assert ev[278][3]=="EOBJECT2" and t["QuestListenerParams[27].Listener"]==2006423
    assert ops["OnScene00030"][167][3]=="QuestReward" and ops["OnScene00030"][173][3]=="QuestCompleted"
    for j in range(10):
        stage,slot,pc,count=(1,3+j,57+j*13,4) if j<4 else (3,13+j-4,149+(j-4)*13,6)
        name=f"ENEMY{j}"
        assert ev[pc][3]==name and ev[pc+3][2]==count and ev[pc+4][3]=="GetQuestUI8AL" and ev[pc+7][0]=="LT"
        pre=f"QuestListenerParams[{slot}]."
        assert t[pre+"ActorSpawnSeq"]==stage and t[pre+"ConditionValue"]==tab[name]
        obj=t[pre+"Listener"]
        check(tab[name],obj,9)
        proof.append([obj,tab[name]])
assert len(proof)==10

import subprocess,difflib,struct,math
audit=b.module(WORK/"sb-base/68060-intro")
evidence=[]
for zone,targets in [(398,[2006423,2005489]),(402,[1012797,2006363]),(419,[1016049])]:
    _,buf,_,_,layers=audit.area_layout(zone)
    for layer in layers:
        for o in layer.get("objects",[]):
            at=o["at"]
            obj=audit.local.u32(buf,at+48)
            if obj in targets or o["id"] in (5890159,6093732,6093733):
                evidence.append([zone,layer["name"],at,o["id"],audit.local.u32(buf,at),obj,*struct.unpack_from("<3f",buf,at+12)])
assert [x[:6] for x in evidence]==[
 [398,"QST_HeaVna309",28896,5856306,45,2005489],
 [398,"QST_HeaVna314",33500,5941705,45,2006423],
 [402,"QST_HeaVna703",15084,5867511,8,1012797],
 [402,"QST_HeaVna703",15788,5933502,45,2006363],
 [402,"QST_WARP_01",32716,5890159,40,1],
 [419,"QST_HeaVnb108",45528,6081134,8,1016049],
 [419,"QST_HeaVnb108",45684,6093732,8,1016060],
 [419,"QST_HeaVnb108",45772,6093733,8,1016061]]
assert math.dist(evidence[1][6:],[394.380707,-93.953697,731.830078])<.001 and 5941705 not in levels
assert k["receiver"]["enpcBaseId"]==2006423 and k["rewards"]["gil"]==626 and t["ExpFactor"]==400
plans=["            67151=>new Payout(626,400,[],[]),\n"]
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"dt-base/lab-objects/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (LabObjectsProofManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (TrailReportManaged(questId)) return Refuse("'+action+'",questId,"trailreport-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","TrailReportSettlement",body.replace("PaySun","PayTrailReport"))
patch=walking.write_patch(HERE/"trailreport.patch","EventTrailReport",(HERE/"Rule.cs.in").read_text(encoding="utf8"))
stack=[WORK/p for p in read(WORK/"dt-base/lab-objects/verified.json")["patches"]]+[guard,pay,patch]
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
    (tree/"rows.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==6 and result["victories"]==12 and result["denied"]>654,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,quest=67151,proof=proof,layouts=evidence,digest=digest,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
