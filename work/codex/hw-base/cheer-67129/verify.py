from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="691f243e"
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
assert [i for i,r in native.rows("Emote",["Name","UnlockLink"]).items() if r["Name"]=="激勵" and r["UnlockLink"]==0]==[30]
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([67129]):
    assert k["requirements"]["previous"]==[67128] and not k["enabled"]
    s=k["steps"][1]
    assert s["type"]=="unresolved" and "激勵" in s["todos"][0]["text"] and s["todos"][0]["qty"]==3
    assert tab["ACTION_TIMELINE_TALK_JOKE"]==4220 and "EMOTE0" not in tab
    ev=ops["IsAcceptEvent"]
    for i,(pc,actor,slot,level,field) in enumerate([(12,1,1,5885258,"UI8BL"),(45,3,4,5857497,"UI8AL"),(66,4,6,5857501,"UI8BH")],1):
        npc=tab[f"ACTOR{actor}"]
        assert ev[pc-4][3]==f"ACTOR{actor}" and ev[pc-1][2]==1
        assert ev[pc][3]=="GetQuest"+field and ev[pc+3][0]=="LE"
        assert ev[pc+7][3]=="GetQuestBitFlag8" and ev[pc+9][2]==i and ev[pc+11][3] is False
        assert t[f"QuestListenerParams[{slot}].Listener"]==npc
        l=short.u.native("Level",{level})[level]
        assert (l["Object"],l["Territory"],l["Type"])==(npc,401,8)
        assert (npc,level) in [(a["enpcBaseId"],a["levelRow"])for a in s["targetEnpc"]]
        proof.append(dict(npc=npc,field=field,bit=i,level=level,pc=pc,slot=slot))
    assert ops["GetTodoArgs"][13][3]==ops["IsTodoChecked"][12][3]=="GetQuestUI8AH" and ops["GetTodoArgs"][16][2]==3
    assert k["rewards"]["gil"]==545 and k["rewards"]["expFactor"]==400
    options=k["rewards"]["optionalItems"]
    assert len(options)==5
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
assert len(proof)==3
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
body=body[:body.index("            70419=>")]+f"            67129=>new Payout(545,400,[],[{awards}]),\n"+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","CheerSettlement",body.replace("PaySun","PayCheer"))
patch=walking.write_patch(HERE/"cheer.patch","CheerVisit",(HERE/"Rule.cs.in").read_text(encoding="utf8"))
stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[pay,patch]
def setup(tree):
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==30 and result["high"]==24 and result["denied"]==1290
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,actionCandidate=30,digest=digest,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
