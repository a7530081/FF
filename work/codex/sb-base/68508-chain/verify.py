from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="c2ae48e3"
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
(n,t,k,line,ref,ops,tab,seqs,digest),=short.sources([68508])
assert k['requirements']['previous']==[68507] and k['level']==70 and not k['enabled']
assert [t[f'TodoParams[{i}].ToDoLocation[0]'] for i in range(8)]==[7074922,7074874,7081665,7081922,7081796,7074875,7074875,6865805]
assert (t['IssuerStart'],t['IssuerLocation'])==(1024063,7074872)
for slot,stage,npc,lv,area in [(1,1,2009048,7074922,621),(2,2,1024065,7074874,621),(7,3,1024066,7081665,737),
        (10,4,5020000,7081922,737),(11,4,1024065,7074874,621),(12,5,1024206,7081796,737),
        (14,6,1024068,7074875,621),(17,7,1024068,7074875,621),(23,255,1019468,6865805,635)]:
    assert t[f'QuestListenerParams[{slot}].Listener']==npc and t[f'QuestListenerParams[{slot}].ActorSpawnSeq']==stage
    assert levels[lv]==dict(Type=51 if slot==10 else 45 if slot==1 else 8,Object=0 if slot==10 else npc,Territory=area)
a=ops['IsAcceptEvent']
assert [a[i][-1] for i in (125,128,134,137,146,149,182,185,218,221)]==['SEQ_4','BASE_ID_TERRITORY_TYPE','ACTOR2','GetQuestUI8AL','SEQ_5','ACTOR8','SEQ_6','ACTOR9','SEQ_7','ACTOR9']
assert k['steps'][4]['targetEnpc'][0]['levelRow']==None and k['steps'][4]['type']==k['steps'][7]['type']=='unresolved'
sys.path.insert(0,str(HAND/'duty-return'))
import collect_pairs as c
texts={i:(key,value) for i,key,value in read(c.branch.ARCHIVE/'tables/quest/029/StmBdb111_02972.json')['rows']}
assert '芙朵拉' in texts[4][1] and '莉瑟' in texts[5][1]
assert texts[73][1]==texts[76][1]==texts[77][1] and '王宮' in texts[77][1]
assert '阿雷恩瓦爾德' in k['steps'][4]['todos'][0]['text']
assert ops['OnScene00014']==ops['OnScene00016']==ops['OnScene00018']
assert ops['OnScene00016'][-6][-1]==texts[77][0] and ops['OnScene00016'][-2][:3]==('RETURN',3,2)
assert ops['OnScene00005'][-9][-1]==texts[73][0] and ops['OnScene00005'][-3][-1]=='CancelEventScene'
assert ops['OnScene00001'][35][:3]==('CALL',4,5)
assert [ops['OnScene00028'][i][-1]for i in (698,704)]==['QuestReward','QuestCompleted']
assert [(int(f[7:]),tab[r[i+1][3]])for f,r in ops.items()if f.startswith('OnScene')for i,x in enumerate(r)if x[3]=='PlayCutScene']==[(6,1628),(15,1630),(15,1631),(15,1632),(17,1633),(19,1634),(28,1635),(28,1636)]
assert [tab[ops['OnScene00022'][j][-1]]for j in (1,4)]==[7074876,7074877]
assert ops['OnScene00011'][35][-1]=='YesNoQuestBattle' and tab[ops['OnScene00011'][36][-1]]==5024
assert t['GilReward']==3481 and t['ExpFactor']==20 and t['Reward[0]']==21066 and t['ItemCountReward[0]']==1
plans=["            68508=>new Payout(3481,20,[new(21066,1,false)],[]),\n"]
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
    new=new.replace(anchor,'        if (PalaceManaged(questId)) return Refuse("'+action+'",questId,"palace-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","PalaceSettlement",body.replace("PaySun","PayPalace"))
patch=walking.write_patch(HERE/"palace.patch","EventPalace",(HERE/"Rule.cs.in").read_text(encoding="utf8"))
stack=[WORK/p for p in read(WORK/'hw-base/67775-chain/verified.json')['patches']]+[guard,pay,patch]
progress='src/Reimagined.Runs/ClientQuests.cs'
anchor='    public BattleTransition.Event? ReturnChainWin { get; set; }'
before='    public SortedSet<long>? Credited { get; set; }\n    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]\n'+anchor+'\n'
after=before+'    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]\n    public string? PalaceHistory { get; set; }\n'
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
assert result['paid']==8 and result['denied']>=200 and result['paths']==8
record=dict(base=BASE,registered=False,live=False,synthetic=True,quest=68508,dispatch="OPEN",chosenScene=None,digest=digest,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
