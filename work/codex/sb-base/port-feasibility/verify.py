from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="eafdc2a5"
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
import struct,math
audit=b.module(WORK/"sb-base/68060-intro")
coords=native.rows("Level",["X","Y","Z"])
layouts={}
for zone,name in ((613,"QST_StmBda302"),(614,"QST_StmBda503")):
    _,buf,_,_,layers=audit.area_layout(zone)
    layer,=[l for l in layers if l["name"]==name]
    for o in layer.get("objects",[]):
        at=o["at"]
        actor=audit.local.u32(buf,at+48)
        if actor not in (2007848,1019912,1023650,*range(2007926,2007931),*range(2008188,2008194)):continue
        level=o["id"]
        assert actor not in layouts and levels[level]==dict(Territory=zone,Object=actor,Type=audit.local.u32(buf,at))
        assert math.dist([coords[level][a]for a in "XYZ"],struct.unpack_from("<3f",buf,at+12))<.002
        layouts[actor]=[name,at,level]
assert len(layouts)==14 and layouts[1023650]==["QST_StmBda302",52704,7010345]
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([68014,68483,68069]):
    assert not k["enabled"] and k["requirements"]["previous"]==[68057 if n==68483 else n-1] and k["level"]==(62 if n==68014 else 67)
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    slots={68014:[[4],[15],[18]],68483:[[5],[9,13,14],[16],[20,21,22,26,27,28],[29]],68069:[[3],[8],[13],[19]]}[n]
    defs=[(int(f[7:]),tab[r[i+1][3]])for f,r in ops.items()if f.startswith("OnScene")for i,x in enumerate(r)if x[3]=="PlayCutScene"]
    assert defs==([(7,1409)] if n==68014 else [])
    if n==68483:
        assert (tab["ITEM0"],tab["ITEM1"],tab["ACTOR0"])==(2002176,2002177,1020232)
        assert [ops["GetTodoArgs"][i][2]for i in (24,40)]==[3,6]
        assert [ops["IsEventItemUsable"][i][3]for i in (9,12,15,28,31,34)]==["SEQ_1","EOBJECT0","ITEM0","SEQ_3","EOBJECT4","ITEM0"]
        assert ops["getNpcTradeItemInfo"][30][3]=="ITEM1" and ops["getNpcTradeItemInfo"][31][2]==15
        r=ops["GetEventItems"]
        assert [r[j+1][3]for j,x in enumerate(r)if x[3]=="ITEM1"]==["GetQuestUI8CL","GetQuestUI8BL","GetQuestUI8EH","GetQuestUI8BL"]
    if n==68069:
        assert native.rows("Item",["CanBeHq"],{19817})[19817]["CanBeHq"]
        assert "hq" not in k["rewards"]["items"][0] and not any("HQ" in f and not f.startswith("Optional")for f in t)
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
            territory={68014:613,68483:614,68069:612}[n]
            bit=0
            if n==68483 and stage in (2,4):
                bit=([9,13,14] if stage==2 else [20,21,22,26,27,28]).index(slot)+1
                counter=("BL","AL","BH") if stage==2 else ("DH","AL","BH","BL","CH","CL")
                assert any(tab.get(ev[j-11][3])==actor and ev[j-7][3]=="GetQuestUI8"+counter[bit-1] and ev[j+2][2]==bit for j,x in enumerate(ev)if x[3]=="GetQuestBitFlag8")
            m,=set(marker)
            level=layouts[actor][2] if actor in layouts else m
            assert levels[level]["Object"]==actor and levels[level]["Territory"]==territory
            if stage==255:assert actor==k['receiver']['enpcBaseId']
            assert levels[m]["Territory"]==territory
            area=levels[m]["Territory"]
            rows.append([stage,slot,kind,actor,level,m,bit,scene,area])
            generated.append("        new("+",".join(map(str,[n,*rows[-1]]))+"),")
    exp=400
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==exp and not k["rewards"]["systemRewards"]
    fixed=k["rewards"]["items"]
    assert [(x["itemId"],x["count"])for x in fixed]=={68014:[],68483:[],68069:[(19817,1)]}[n]
    if fixed:assert (t["Reward[0]"],t["ItemCountReward[0]"])==(fixed[0]["itemId"],fixed[0]["count"])
    options=k["rewards"]["optionalItems"]
    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest,Plan=defs,Items=[dict(Id=o["itemId"],Count=o["count"],Hq=o["hq"])for o in options]))
    fixed=",".join("new(%d,%d,fixedHq)"%(x["itemId"],x["count"]) for x in fixed)
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},{exp},[{fixed}],[{awards}]),\n")
assert len(proof)==3
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"hw-base/67775-chain/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (ReturnChainManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (PortLedgerProofManaged(questId)) return Refuse("'+action+'",questId,"portledgerproof-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","PortLedgerProofSettlement",body.replace("PaySun","PayPortLedgerProof").replace("int choice,bool enabled=false","int choice,bool fixedHq,bool enabled=false"))
patch=walking.write_patch(HERE/"portledgerproof.patch","EventPortLedgerProof",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"hw-base/67775-chain/verified.json")["patches"]]+[guard,pay,patch]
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
    (tree/"portledgerproof.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
print(result,flush=True)
assert result["qualityDenied"]==48 and result["capacityDenied"]==270 and result["distributions"]==3003
assert result["paid"]==41 and result["high"]==32 and result["denied"]>480,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,layouts=layouts,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
