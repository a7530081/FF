from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="e54171fe"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([70903,70904,70905]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["level"]==100
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    slots={70903:[[0],[5,6,7],[9],[13],[14]],70904:[[1],[2],[4,5,6,7,8],[15],[22],[23],[28],[35],[36],[41],[50,51,52,53],[63]],70905:[[0,1,2],[9],[16],[17],[24,25,26,27],[35],[43],[54],[56]]}[n]
    defs=[(int(f[7:]),tab.get(r[i+1][3],r[i+1][3]))for f,r in ops.items()if f.startswith("OnScene")for i,x in enumerate(r)if x[3]=="PlayCutScene"]
    assert defs=={70903:[(18,3677)],70904:[(4,"LOC_NCUT_01")],70905:[(16,"LOC_NCUT_01"),(70,"LOC_NCUT_02"),(70,"LOC_NCUT_03")]}[n]
    assert k["issuer"]["territoryId"]=={70903:1171,70904:1186,70905:1299}[n]
    if n==70903:
        assert tab["TERRITORYTYPE0"]==1186 and ops["GetTodoArgs"][24][2]==3
    else:
        r=ops["IsEventItemUsable"]
        use=[(x[3],tab[r[i+3][3]],tab[r[i+6][3]],r[i+11][2])for i,x in enumerate(r)if str(x[3]).startswith("SEQ_")]
        assert use==([("SEQ_4",2014879,2003767,1),("SEQ_5",2014880,2003789,1),("SEQ_8",2014881,2003768,1)] if n==70904 else [("SEQ_3",2014909,2003769,1)])
    if n==70904:
        assert tab["TERRITORYTYPE0"]==1299
        for j,direction in enumerate(("N_W","N_E","S_W","S_E")):
            r=ops[f"OnScene{61+2*j:05d}"]
            assert r[5][3]=="PLANDEF_CIRCUIT_FREEWORK_"+direction and any(x[3]=="ProgressTodo" for x in r)
    if n==70905:
        assert ops["GetTodoArgs"][48][2]==4
        r=ops["getNpcTradeItemInfo"]
        assert (r[27][3],tab[r[30][3]],tab[r[34][3]],r[35][2])==("SEQ_6",1054928,2003770,1)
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
            territory=(1191 if n==70903 and stage<=3 else 1186 if n==70903 or n==70904 and stage==1 else 1207 if n==70905 and stage==255 else 1299)
            bit=1 if kind==8 else slot-23 if n==70905 and stage==5 else 0
            if n==70905 and stage==5:
                assert any(tab.get(ev[j-11][3])==actor and ev[j-7][3]=="GetQuestUI8"+["CH","BH","BL","AL"][bit-1] and ev[j+2][2]==bit for j,x in enumerate(ev)if x[3]=="GetQuestBitFlag8")
            if (n,stage) in ((70904,3),(70905,1),(70905,5)):
                m=marker[0]
                assert set(marker)=={(70904,3):{11874075},(70905,1):{12022050},(70905,5):{11874062}}[n,stage]
                found=[i for i,v in levels.items()if v==dict(Type=45,Object=actor,Territory=1299)]
                assert len(found)<=1
                level=found[0] if found else 0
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
    exp=0
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==exp and not k["rewards"]["systemRewards"]
    fixed=k["rewards"]["items"]
    assert [(x["itemId"],x["count"])for x in fixed]=={70903:[],70904:[],70905:[]}[n]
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
for line in (WORK/"dt-base/escort-bridge/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (EscortBridgeProofManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (LabObjectsProofManaged(questId)) return Refuse("'+action+'",questId,"labobjectsproof-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","LabObjectsProofSettlement",body.replace("PaySun","PayLabObjectsProof"))
patch=walking.write_patch(HERE/"labobjectsproof.patch","EventLabObjectsProof",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"dt-base/escort-bridge/verified.json")["patches"]]+[guard,pay,patch]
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
    (tree/"labobjectsproof.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==360 and result["high"]==0 and result["denied"]>480,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
