from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="dbc7d821"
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
(n,t,q,line,ref,ops,tab,seqs,digest),=short.sources([68841])
assert q["requirements"]["previous"]==[68840] and q["level"]==72 and not q["enabled"]
assert tab["ITEM0"]==2002532 and tab["EOBJECT0"]==2009814
assert [ops["GetEventItems"][i][3] for i in (14,15,25,26)]==["ITEM0","GetQuestUI8BH","ITEM0","GetQuestUI8CL"]
assert ops["GetTodoArgs"][21][3]=="GetQuestUI8AH" and ops["GetTodoArgs"][24][2]==4
targets=[]
levels=short.u.native("Level",{7935371,7921460,7921461,7921463,7921465,7935372})
for i,(field,level) in enumerate(zip(["CH","AL","BH","BL"],[7921460,7921461,7921463,7921465])):
    actor="ACTOR"+str(i+1)
    ann=ops["IsAnnounce"];pc=110+i*21
    assert ann[pc][3]==actor and ann[pc+4][3]=="GetQuestUI8"+field and ann[pc+13][2]==i+1
    trade=ops["getNpcTradeItemInfo"];pos=14+i*22
    assert trade[pos][3]==actor and trade[pos+4][3]=="ITEM0" and trade[pos+5][2]==1
    scene=13+i*3
    op=ops["OnScene%05d"%scene]
    assert op[25][3]=="NpcTrade" and op[26][3]=="NPC_TRADE_INVENTORY_MODE_EVENT" and op[30]==("EQ",0,6,1)
    assert (levels[level]["Territory"],levels[level]["Type"],levels[level]["Object"])==(813,8,tab[actor])
    targets.append([tab[actor],level,scene,"UI8"+field,i+1])
assert levels[7935371]["Object"]==2009814 and levels[7935372]["Type"]==51
assert ops["IsAcceptEvent"][263][3]=="BASE_ID_TERRITORY_TYPE" and tab[ops["IsAcceptEvent"][269][3]]==1028955
assert q["steps"][5]["targetEnpc"][0]["levelRow"] is None

assert ops["IsAcceptEvent"][260][3]=="SEQ_5" and q["steps"][5]["areaRows"][0]["rows"]==[7935372]
for place,obj,area in [(7921385,1028947,813),(7921433,1028955,813),(7921472,1028956,816)]:
    row=short.u.native("Level",{place})[place]
    assert (row["Object"],row["Territory"])==(obj,area)
assert levels[7935372]["Territory"]==813 and (row:=short.u.native("Level",{7921433})[7921433])
assert all(levels[7935372][i]==row[i] for i in ["X","Z"])
assert ops["OnScene00031"][28][3]=="YesNoQuestBattle"
assert [ops["OnScene00043"][i][3] for i in [0,3]]==["YesNo","DEFAULT_NO"]
assert ops["OnScene00043"][5]==("RETURN",3,2,0)
assert [ops["OnScene00044"][i][3] for i in [87,93]]==["QuestReward","QuestCompleted"]
assert t["GilReward"]==0 and t["ExpFactor"]==400
items=native.rows("Item",["CanBeHq"])
assert all(t[f"Reward[{i}]"]==26740+i and t[f"ItemCountReward[{i}]"]==1 and items[26740+i]["CanBeHq"] is False for i in range(4))
plans=["            68841=>new Payout(0,400,[new(26740,1,false),new(26741,1,false),new(26742,1,false),new(26743,1,false)],[]),\n"]
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/'hw-base/67775-chain/guard.patch').read_text(encoding='utf8').splitlines():
    if line.startswith('+        if (ReturnChainManaged'):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("accept","talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (ScoutManaged(questId)) return Refuse("'+action+'",questId,"scout-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","ScoutSettlement",body.replace("PaySun","PayScout"))
patch=walking.write_patch(HERE/"scout.patch","EventScout",(HERE/"Rule.cs.in").read_text(encoding="utf8"))
stack=[WORK/p for p in read(WORK/'hw-base/67775-chain/verified.json')['patches']]+[guard,pay,patch]
progress='src/Reimagined.Runs/ClientQuests.cs'
anchor='    public BattleTransition.Event? ReturnChainWin { get; set; }'
before='    public SortedSet<long>? Credited { get; set; }\n    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]\n'+anchor+'\n'
after=before+'    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]\n    public string? ScoutHistory { get; set; }\n'
ref=subprocess.check_output(['git','show',BASE+':'+progress],cwd=WORK).decode().replace('\r\n','\n')
line=before.splitlines()[0]+'\n'
assert ref.count(line)==1
prior=ref.replace(line,before)
current=ref.replace(line,after)
save=HERE/'history.patch'
save.write_bytes(('diff --git a/'+progress+' b/'+progress+'\n'+''.join(difflib.unified_diff(prior.splitlines(True),current.splitlines(True),'a/'+progress,'b/'+progress,n=2))).replace('\n \n','\n\n').encode())
stack.append(save)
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
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    seed=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding='utf8')
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes(seed.encode())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
print(result)
assert result['paid']==24 and result['denied']>=200 and result['paths']==24
record=dict(base=BASE,registered=False,live=False,synthetic=True,quest=68841,dispatch="OPEN",chosenScene=None,digest=digest,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
