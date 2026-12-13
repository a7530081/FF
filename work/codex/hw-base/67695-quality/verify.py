from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="3c9ff4b2"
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
generated=[]
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([67695,67696,67698]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1]
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    for s in k["steps"][1:]:
        stage=s["seq"]
        if n==67695 and stage==1:
            actors=[(5020000,6096574,51)]
            assert tab["TERRITORYTYPE0"]==463 and ev[44][3]=="BASE_ID_TERRITORY_TYPE"
        elif n==67696 and stage==2:
            actors=[(5000000,6082117,49),(4364,6082114,9),(4365,6082115,9)]
            assert tab["EVENTRANGE0"]==6082117 and ev[47][3]=="GetQuestBitFlag8"
            for i in (61,74):assert ev[i][3]=="GetQuestUI8AL" and ev[i-1][2]==2
        elif n==67695 and stage==255:actors=[(2006610,6081165,45)]
        elif n==67696 and stage==3:actors=[(2006607,6082109,45)]
        else:actors=[(a["enpcBaseId"],a["levelRow"],8)for a in s["targetEnpc"]]
        assert actors
        for j,(actor,pos,kind) in enumerate(actors):
            if not pos:
                assert actor==1016031
                pos=6081140
            l=short.u.native("Level",{pos})[pos]
            assert l["Type"]==kind and (kind==51 or l["Object"]==actor)
            slot,=[i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==actor and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
            if kind in (9,49):assert t[f"QuestListenerParams[{slot}].ConditionValue"]==pos
            scene=action=bit=0
            field="UI8AL"
            if stage==255:
                scene,=[int(f[7:])for f,r in ops.items()if f.startswith("OnScene")and any(x[3]=="QuestReward"for x in r)]
                assert any(x[3]=="QuestCompleted"for x in ops[f"OnScene{scene:05d}"])
                if n==67695:
                    action=tab["EVENT_ACTION_WAITING2_MIDDLE"]
                    assert action==12 and tab["EOBJECT0"]==actor
            elif (n,stage) in [(67695,3),(67698,2)]:
                field=["UI8BL","UI8AL","UI8BH"][j]
                assert ops["GetTodoArgs"][(29 if n==67695 else 21)+8*j][3]=="GetQuest"+field
                if n==67695:
                    scene=9+j*3
                    assert ops[f"OnScene{scene:05d}"][37][3]=="NpcTrade"
                    r=ops["getNpcTradeItemInfo"]
                    pc=22+j*22
                    assert tab[r[pc-4][3]]==actor and tab[r[pc][3]]==2001899 and r[pc+1][2]==1
                    assert ops["GetEventItems"][31][3]=="GetQuestUI8CH"
                elif j==2:
                    assert ev[174][3]=="GetQuestUI8BH" and ev[183][2]==3
                    bit=3
            elif kind not in (51,9):
                bit=1
                if kind==45:
                    action=tab["EVENT_ACTION_WAITING_SHOR"]
                    assert action==11 and tab["EOBJECT1"]==actor
            row=dict(Id=n,Stage=stage,Slot=slot,Actor=actor,Level=pos,Area=l["Territory"],Scene=scene,Action=action,Bit=bit,Field=field)
            rows.append(row)
            generated.append("        new("+",".join(map(json.dumps,row.values()))+"),")
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==20 and t["GilReward"]==gil
    options=k["rewards"]["optionalItems"]
    items=k["rewards"]["items"]
    assert not (options and items)
    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest,
        Items=[dict(Id=o["itemId"],Count=o["count"])for o in items+options]))
    for i,x in enumerate(items):
        assert [x["itemId"],x["count"]]==[t[f"Reward[{i}]"],t[f"ItemCountReward[{i}]"]]
    fixed=",".join("new(%d,%d,false)"%(x["itemId"],x["count"])for x in items)
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},20,[{fixed}],[{awards}]),\n")
assert len(proof)==3
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"hw-base/travel-contacts/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (TravelManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (CaveManaged(questId)) return Refuse("'+action+'",questId,"cave-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
assert body.count('new(13637,3,false),new(13638,3,false)')==1
body=body.replace("int choice,bool enabled=false","int choice,bool q1,bool q2,bool enabled=false").replace("new(13637,3,false),new(13638,3,false)","new(13637,3,q1),new(13638,3,q2)")
pay=walking.write_patch(HERE/"pay.patch","CaveSettlement",body.replace("PaySun","PayCave"))
patch=walking.write_patch(HERE/"cave.patch","EventCave",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"hw-base/travel-contacts/verified.json")["patches"]]+[HAND/"fixed-quality-15/quality.patch",guard,pay,patch]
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
    (tree/"cave.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
print(result,flush=True)
assert result["paid"]==114 and result["qualities"]==[12]*4 and result["denied"]>1000
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
