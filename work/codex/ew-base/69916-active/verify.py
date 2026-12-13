from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="a6904038"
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
(n,t,q,line,ref,ops,tab,seqs,digest),=short.sources([69916])
assert q['requirements']['previous']==[69915] and q['level']==82 and not q['enabled']
assert q['steps'][-1]['targetEnpc'][0]['levelRow'] is None
assert q['steps'][-1]['areaRows'][0]['rows']==[9033357]
assert [t['QuestListenerParams[42].'+f]for f in ['Listener','ActorSpawnSeq','ActorDespawnSeq','QuestUInt8A','VisibleBool','CanTargetBool']]==[1038780,255,5,1,True,False]
assert [r for r,a in levels.items() if a['Object']==1038780 and a['Type']==8]==[8948946]
for r,obj in [(8948880,1038769),(8948883,1038771),(8948889,1038773),(8948932,1038776),(8869779,1038500),(8952906,1038760),(8948946,1038780)]:
    assert levels[r]['Territory']==962 and levels[r]['Object']==obj
assert levels[9033357]['Type']==51 and levels[9033357]['Territory']==962
for fn in ('IsAcceptEvent','IsAnnounce'):
    code=ops[fn]
    assert [code[j][3] for j in (371,374)]==['SEQ_FINISH','ACTOR19'] and tab['ACTOR19']==1038780
    assert code[377:379]==[('LOADBOOL',7,1,0),('RETURN',7,2,0)]
assert [ops['OnScene00044'][j][3]for j in (22,28)]==['QuestReward','QuestCompleted']
for i,(slot,obj) in enumerate([(1,1038771),(5,1038773),(10,1038776),(20,1038500),(31,1038760),(42,1038780)]):
    assert t[f'QuestListenerParams[{slot}].Listener']==obj
    assert t[f'QuestListenerParams[{slot}].ActorSpawnSeq']==[1,2,3,4,5,255][i]
for s in (21,32):
    assert t[f'QuestListenerParams[{s}].Listener']==1038776
assert ops['OnScene00044'][4][3]=='PlayCutScene' and tab[ops['OnScene00044'][5][3]]==2623
assert ops['OnScene00001'][117][3]=='QuestAccepted'
assert t['GilReward']==1193 and t['ExpFactor']==400 and t['Reward[0]']==35676 and t['ItemCountReward[0]']==1
assert native.rows('Item',['CanBeHq'])[35676]['CanBeHq'] is False
plans=["            69916=>new Payout(1193,400,[new(35676,1,false)],[]),\n"]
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
    new=new.replace(anchor,'        if (AcademyManaged(questId)) return Refuse("'+action+'",questId,"academy-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","AcademySettlement",body.replace("PaySun","PayAcademy"))
patch=walking.write_patch(HERE/"academy.patch","EventAcademy",(HERE/"Rule.cs.in").read_text(encoding="utf8"))
stack=[WORK/p for p in read(WORK/'hw-base/67775-chain/verified.json')['patches']]+[guard,pay,patch]
progress='src/Reimagined.Runs/ClientQuests.cs'
anchor='    public BattleTransition.Event? ReturnChainWin { get; set; }'
before='    public SortedSet<long>? Credited { get; set; }\n    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]\n'+anchor+'\n'
after=before+'    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]\n    public string? AcademyHistory { get; set; }\n'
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
assert result['paid']==2 and result['denied']>=110 and result['paths']==2
record=dict(base=BASE,registered=False,live=False,synthetic=True,quest=69916,dispatch="OPEN",chosenScene=None,digest=digest,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
