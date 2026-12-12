from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="3d7786c6"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([68031,68032]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["level"]==64
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    if n==68031:
        assert [int(f[7:])for f,r in sorted(ops.items()) if any(x[3]=="Snipe"for x in r)]==[12,17,35]
        for j,scene in enumerate([12,17,35]):
            code=ops[f"OnScene{scene:05d}"]
            assert code[1][3]==f"SNIPE_{j}" and tab[code[1][3]]==8+j and code[4][3]=="SNIPE_RESULT_SUCCESS"
        assert tab["ITEM0"]==2002068 and all(ops["GetEventItems"][i][3]=="GetQuestUI8BH" for i in range(25,92,11))
        assert all(x[3]!="SEQ_2" for x in ev)
        assert tab[ops["OnScene00004"][3][3]]==1426
    else:
        assert tab[ops["OnScene00050"][12][3]]==1427
        assert [i for i,x in native.rows("Emote",["Name"]).items() if x["Name"]=="帝國式軍禮"]==[59]
        assert "帝國式軍禮" in k["steps"][5]["todos"][0]["text"]
        for i in [31,47]:
            code=ops["IsQualified"]
            assert code[i][3]=="IsItemsEquipped" and [tab[x[3]]for x in code[i+1:i+6]]==[20596,20597,20598,20599,20600]
        gear={x["id"]:x["slots"] for x in read(WORK.parents[1]/"data/original-client/items/items.json")["rows"] if 20596<=x["id"]<=20600}
        assert gear==dict(zip(range(20596,20601),[[2],[3],[4],[6],[7]]))
        meta=read(HAND/"objective-args/sources.json")
        raw=(short.m.ARCH/meta[str(n)]["raw"]).read_bytes()
        assert short.m.sha256(raw).hexdigest()==digest
        f=short.m.registered(raw)["IsTodoChecked"]
        for i,stage in [(34,3),(56,5)]:
            code=ops["IsTodoChecked"]
            assert code[i][3]=="GetQuestUI8AH" and code[i+3][0]=="LE" and code[i+3][2]>=256
            assert f.consts[code[i+3][2]-256]==k["steps"][stage]["todos"][0]["qty"]==(1 if stage==3 else 2)
    for step in k["steps"][1:]:
        stage=step["seq"]
        scene=0
        if stage==255:
            scene,=[int(f[7:])for f,r in ops.items()if f.startswith("OnScene") and any(x[3]=="QuestReward" for x in r)]
            code=ops[f"OnScene{scene:05d}"]
            pc,=[i for i,x in enumerate(code) if x[3]=="QuestReward"]
            assert code[pc+6][3]=="QuestCompleted"
        elif n==68031:scene={4:12,5:17,7:35}.get(stage,0)
        targets=step["targetEnpc"]+step["targetEobj"]
        for j,target in enumerate(targets):
            actor=target.get("enpcBaseId",target.get("eobjId"))
            kind=2 if n==68032 and stage==5 else 1
            slot,=[i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==actor and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage and t[f"QuestListenerParams[{i}].QuestUInt8A"]==kind]
            marker=step["areaRows"][0]["rows"][j]
            spec=dict(Type=45 if actor>=2000000 else 8,Object=actor,Territory=614)
            level=target["levelRow"]
            if level is None:level,=[i for i,l in levels.items() if l==spec]
            assert levels[level]==spec and (level==marker or levels[marker]==dict(Type=51,Object=0,Territory=614))
            bit=0 if stage==255 or (n,stage)==(68031,2) else j+1
            if bit:
                idx,=[i for i,x in enumerate(ev) if x[3]==f"SEQ_{stage}"]
                end=next((i for i,x in enumerate(ev)if i>idx and str(x[3]).startswith("SEQ_")),len(ev))
                pc,=[i for i in range(idx,end-13) if tab.get(ev[i][3])==actor and ev[i+11][3]=="GetQuestBitFlag8"]
                field={(68032,3):["BL","AL","BH"],(68032,5):["BH","AL"]}.get((n,stage),["AL"])[j]
                assert ev[pc+4][3]=="GetQuestUI8"+field and ev[pc+3][2]==1 and ev[pc+13][2]==bit
            rows.append([stage,slot,kind,actor,level,marker,bit,scene])
            generated.append("        new("+",".join(map(str,[n,*rows[-1]]))+"),")
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==400 and not k["rewards"]["items"] and not k["rewards"]["systemRewards"]
    options=k["rewards"]["optionalItems"]
    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest,Items=[dict(Id=o["itemId"],Count=o["count"],Hq=o["hq"])for o in options]))
    fixed=""
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},400,[{fixed}],[{awards}]),\n")
assert len(proof)==2
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"sb-base/cliff-patrol/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (CliffManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (WatchManaged(questId)) return Refuse("'+action+'",questId,"watch-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","WatchSettlement",body.replace("PaySun","PayWatch"))
patch=walking.write_patch(HERE/"watch.patch","EventWatch",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"sb-base/cliff-patrol/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"watch.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==24 and result["denied"]>1200,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
