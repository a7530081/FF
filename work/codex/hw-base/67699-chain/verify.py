from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="a7e07151"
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
(n,t,k,line,ref,ops,tab,seqs,digest),=short.sources([67699])
assert k['requirements']['previous']==[67698] and k['level']==60 and not k['enabled']
assert [t[f'TodoParams[{i}].ToDoLocation[0]']for i in range(4)]==[6081113,10200152,6081134,6082717]
assert t['IssuerStart']==1016008 and t['IssuerLocation']==6080790
for slot,stage,npc,lv,area in [(4,1,1016034,6081113,419),(20,2,5020000,10200152,419),
    (22,3,1016049,6081134,419),(27,3,1016060,6093732,419),(28,3,1016061,6093733,419),(32,255,1016050,6082717,433)]:
    assert t[f'QuestListenerParams[{slot}].Listener']==npc and t[f'QuestListenerParams[{slot}].ActorSpawnSeq']==stage
    assert levels[lv]==dict(Type=51 if stage==2 else 8,Object=0 if stage==2 else npc,Territory=area)
raw=subprocess.check_output(['git','show',BASE+':data/story/scenes/67699.json'],cwd=WORK)
import hashlib
assert hashlib.sha256(raw).hexdigest()==read(HERE.parent/'67699-dispatch/verified.json')['sceneSha256']
assert [(int(f[7:]),tab[r[i+1][3]])for f,r in ops.items()if f.startswith('OnScene')for i,x in enumerate(r)if x[3]=='PlayCutScene']==[(1,1054),(22,1055),(22,1056),(22,1057),(34,1058),(36,1059),(36,1060)]
assert ops['OnScene00006'][141][-1]=='YesNoQuestBattle' and tab['QUESTBATTLE0']==150
assert ops['OnScene00035'][6][-1]=='QuestReward' and ops['OnScene00035'][12][-1]=='QuestCompleted'
a=ops['OnScene00024']
assert [tab[a[j+1][-1]] for j,x in enumerate(a) if x[-1]=='BindCharacter']==[6093732,6093733]
assert a[359][-1]=='Menu' and tuple(a[364])==('CALL',5,6,2)
assert [a[i][-1] for i in [365,389]]==[1,2]
assert [i for i in (3,7,24) if any(x[-1]=='Menu' for x in ops[f'OnScene{i:05}'])]==[24]
assert t['GilReward']==10000 and t['ExpFactor']==20
assert [(t[f'Reward[{i}]'],t[f'ItemCountReward[{i}]'])for i in range(2)]==[(13118,1),(13774,1)]
assert [[t[f'{f}[{i}]']for f in ('OptionalItemReward','OptionalItemCountReward','OptionalItemIsHQReward')]for i in range(4)]==[[20610,1,False],[20611,1,False],[20612,1,False],[5825,7,False]]
plans=["            67699=>new Payout(10000,20,[new(13118,1,false),new(13774,1,false)],[new(20610,1,false),new(20611,1,false),new(20612,1,false),new(5825,7,false)]),\n"]
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (HERE.parent/'67775-chain/guard.patch').read_text(encoding='utf8').splitlines():
    if line.startswith('+        if (ReturnChainManaged'):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("accept","talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (SplitManaged(questId)) return Refuse("'+action+'",questId,"split-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","SplitSettlement",body.replace("PaySun","PaySplit"))
patch=walking.write_patch(HERE/"split.patch","EventSplit",(HERE/"Rule.cs.in").read_text(encoding="utf8"))
stack=[WORK/p for p in read(HERE.parent/'67775-chain/verified.json')['patches']]+[guard,pay,patch]
progress='src/Reimagined.Runs/ClientQuests.cs'
anchor='    public BattleTransition.Event? ReturnChainWin { get; set; }'
before='    public SortedSet<long>? Credited { get; set; }\n    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]\n'+anchor+'\n'
after=before+'    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]\n    public string? SplitHistory { get; set; }\n'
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
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
print(result)
assert result['paid']==12 and result['denied']>=300 and result['paths']==12
record=dict(base=BASE,registered=False,live=False,synthetic=True,quest=67699,dispatch="OPEN",chosenScene=None,digest=digest,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
