from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="994505ba"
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
(n,t,q,line,ref,ops,tab,seqs,digest),=short.sources([69167])
assert q['requirements']['previous']==[69166] and q['level']==77 and not q['enabled']
assert q['steps'][2]['areaRows'][0]['rows']==[7944334,7942275]
for i,obj in [(31,5020000),(32,1030179)]:
    assert t[f'QuestListenerParams[{i}].Listener']==obj and t[f'QuestListenerParams[{i}].ActorSpawnSeq']==2
for r,obj,zone in [(7934836,1030172,814),(7942275,1030179,814),(7942194,1030184,820),(7944334,0,820)]:
    assert levels[r]['Territory']==zone and levels[r]['Object']==obj
assert levels[7944334]['Type']==51 and tab['ACTOR13']==1030179
src=short.read(short.h/'objective-args/sources.json')[str(n)]
fs=short.m.registered((short.m.ARCH/src['raw']).read_bytes())
a=ops['IsAcceptEvent']
assert [a[j][3]for j in (233,236,242,245)]==['SEQ_2','BASE_ID_TERRITORY_TYPE','ACTOR13','GetQuestUI8AL']
assert a[239:241]==[('LOADBOOL',7,1,0),('RETURN',7,2,0)]
assert a[248]==('LT',1,7,260) and fs['IsAcceptEvent'].consts[4]==1
assert ops['IsTodoChecked'][23][3]=='GetQuestUI8AL' and ops['IsTodoChecked'][26]==('LE',1,261,5) and fs['IsTodoChecked'].consts[5]==1
assert ops['IsAnnounce'][245:248]==[('LOADBOOL',7,1,0),('LOADBOOL',8,1,0),('RETURN',7,3,0)]
assert ops['OnScene00014'][37][3]=='YesNoQuestBattle'
assert tab[ops['OnScene00034'][7][3]]==8019499 and levels[8019499]['Territory']==820
assert tab[ops['OnScene00035'][10][3]]==2042
assert [ops['OnScene00037'][j][3]for j in (39,45)]==['QuestReward','QuestCompleted']
assert t['GilReward']==2474 and t['ExpFactor']==400 and not q['rewards']['items'] and not q['rewards']['optionalItems']
plans=["            69167=>new Payout(2474,400,[],[]),\n"]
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
    new=new.replace(anchor,'        if (BubbleManaged(questId)) return Refuse("'+action+'",questId,"bubble-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","BubbleSettlement",body.replace("PaySun","PayBubble"))
patch=walking.write_patch(HERE/"bubble.patch","EventBubble",(HERE/"Rule.cs.in").read_text(encoding="utf8"))
stack=[WORK/p for p in read(WORK/'hw-base/67775-chain/verified.json')['patches']]+[guard,pay,patch]
progress='src/Reimagined.Runs/ClientQuests.cs'
anchor='    public BattleTransition.Event? ReturnChainWin { get; set; }'
before='    public SortedSet<long>? Credited { get; set; }\n    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]\n'+anchor+'\n'
after=before+'    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]\n    public string? BubbleHistory { get; set; }\n'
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
assert result['paid']==6 and result['denied']>=1530 and result['paths']==6
record=dict(base=BASE,registered=False,live=False,synthetic=True,quest=69167,dispatch="OPEN",chosenScene=None,digest=digest,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
