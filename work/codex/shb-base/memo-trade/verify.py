from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="2bcc7538"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([68829,68852]):
    first=n==68829
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["level"]==(70 if first else 73)
    issuer=k["issuer"]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    slots=[[0,1,2],[12]]if first else [[0],[2,3,4],[6],[8]]
    defs=[]
    trade=ops["getNpcTradeItemInfo"]
    j=18 if first else 26
    assert (tab[trade[j][3]],trade[j+1][2])==((2002618,3) if first else (2002538,6))
    items=ops["GetEventItems"]
    assert [items[i+1][3] for i,x in enumerate(items)if x[3]==("ITEM1" if first else "ITEM0")]==(["GetQuestUI8BH"]*2 if first else ["GetQuestUI8CH","GetQuestUI8BH","GetQuestUI8BH"])
    assert ops["GetTodoArgs"][16 if first else 24][2]==3
    if first:
        assert [tab["ITEM0"],tab["ACTOR4"]]==[2002717,5010000]
        assert [ops["IsEventItemUsable"][i][3]for i in (9,12,15)]==["SEQ_1","ACTOR4","ITEM0"]
        for slot,kind in [(10,1),(11,8)]:
            assert [t[f'QuestListenerParams[{slot}].{field}'] for field in ('Listener','ActorSpawnSeq','ConditionType','ConditionValue','QuestUInt8A')]==[5010000,1,2,815,kind]
        assert [items[j][-1] for j in (21,26,37,42)]==['GetQuestUI8BH','GetQuestUI8BL']*2
        assert [ops['OnScene00019'][i][-1] for i in (0,4)]==['SystemTalk']*2
        assert ops['OnScene00021'][43][-1]=='NpcTrade'
        assert [ops['OnScene00022'][i][-1]for i in (716,722,728)]==['QuestReward','QuestCompleted','CancelNpcTrade']
        assert ops['OnScene00022'][720:722]==[('TEST',7,0,0),('JMP',0,728,0)]
        assert t["QuestListenerParams[11].Listener"]==5010000 and t["QuestListenerParams[11].QuestUInt8A"]==8
        r=ops["OnScene00005"]
        assert r[34][0]=="EQ" and r[34][3]==2 and r[35][2]==46 and r[45][2]==57
        assert any(x[3]=="CancelEventScene" for x in r[46:57])
        assert any(x[3]=="SystemTalk"for x in ops["OnScene00019"])
        for idx,place in enumerate([7926354,7926356,7926357]):
            scene=3+idx*2
            key=ops[f"OnScene{scene:05d}"][1][3]
            assert key==f"LOC_BIND_ACTOR{idx+4}"
            distances=[math.dist(list(coords[place].values()),list(coords[v].values()))for v in (7943702,7943706,7943707)]
            assert distances[idx]<2.3 and min(distances)==distances[idx] and tab[key]==[7943702,7943706,7943707][idx]
            layouts[place]=[scene,tab[key],distances]
    else:
        assert tab["CUTSCENE0"]==1995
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
            territory=815 if first else 816
            bit=slot+1 if first and stage==1 else slot-1 if not first and stage==2 else 0
            if bit:
                counter="AL" if first else ("BL","AL","BH")[bit-1]
                assert any(tab.get(ev[j-11][3])==actor and ev[j-7][3]=="GetQuestUI8"+counter and ev[j+2][2]==bit for j,x in enumerate(ev)if x[3]=="GetQuestBitFlag8")
                level,=[i for i,v in levels.items()if v==dict(Type=45,Object=actor,Territory=territory)]
                def distance(i):return math.dist(list(coords[level].values()),list(coords[i].values()))
                m=min(marker,key=distance)
                if first:scene=layouts[level][0]
                else:layouts[level]=[m,distance(m)]
            else:
                m,=marker
                level=m
                assert levels[m]["Object"]==actor
            if stage==255:assert actor==k['receiver']['enpcBaseId']
            assert levels[m]["Territory"]==territory
            area=levels[m]["Territory"]
            rows.append([stage,slot,kind,actor,level,m,bit,scene,area])
            generated.append("        new("+",".join(map(str,[n,*rows[-1]]))+"),")
    exp=400
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==exp and not k["rewards"]["systemRewards"]
    fixed=k["rewards"]["items"]
    assert [(x["itemId"],x["count"])for x in fixed]=={68829:[(26827,1)],68852:[(7569,3)]}[n]
    if fixed:assert (t["Reward[0]"],t["ItemCountReward[0]"])==(fixed[0]["itemId"],fixed[0]["count"])
    options=k["rewards"]["optionalItems"]
    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest,Plan=defs,Items=[dict(Id=o["itemId"],Count=o["count"],Hq=o["hq"])for o in options]))
    fixed=",".join("new(%d,%d,false)"%(x["itemId"],x["count"]) for x in fixed)
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},{exp},[{fixed}],[{awards}]),\n")
assert len(proof)==2
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"sb-base/port-ledger/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (PortLedgerProofManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (MemoCollectionManaged(questId)) return Refuse("'+action+'",questId,"memocollection-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","MemoCollectionSettlement",body.replace("PaySun","PayMemoCollection"))
patch=walking.write_patch(HERE/"memocollection.patch","EventMemoCollection",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"sb-base/return-actors/verified.json")["patches"]]+[guard,pay,patch]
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
    (tree/"memocollection.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
print(result,flush=True)
assert result['orders']==42 and result['quantityDenied']==240 and result['badProof']==1146,result
assert result["paid"]==102 and result["high"]==0 and result["denied"]>480,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,layouts=layouts,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
