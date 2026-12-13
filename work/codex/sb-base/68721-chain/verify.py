from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="a110d693"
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
(n,t,k,line,ref,ops,tab,seqs,digest),=short.sources([68721])
assert k['requirements']['previous']==[68720] and k['level']==70 and not k['enabled']
assert [t[f'TodoParams[{i}].ToDoLocation[0]'] for i in range(4)]==[7739239,9940107,7775332,7746829]
assert (t['IssuerStart'],t['IssuerLocation'])==(1026804,7722044)
for slot,stage,npc,lv,area in [(0,1,1026845,7739239,829),(3,2,5020000,9940107,418),
    (4,2,1026845,7739239,829),(5,2,1026804,7722044,621),(6,3,5020000,7775332,351),
    (7,3,1026787,7741251,418),(14,255,1026990,7746829,351)]:
    assert t[f'QuestListenerParams[{slot}].Listener']==npc and t[f'QuestListenerParams[{slot}].ActorSpawnSeq']==stage
    assert levels[lv]==dict(Type=51 if slot in (3,6) else 8,Object=0 if slot in (3,6) else npc,Territory=area)
a=ops['IsAcceptEvent']
assert [a[i][-1] for i in (5,47,50,56,59,68,71,80,83,89)]==['SEQ_1','SEQ_2','BASE_ID_TERRITORY_TYPE','ACTOR1','GetQuestUI8AL','ACTOR0','GetQuestUI8AL','SEQ_3','BASE_ID_TERRITORY_TYPE','ACTOR2']
assert [tab['TERRITORYTYPE'+str(i)] for i in range(4)]==[830,829,418,351]
assert [k['steps'][j]['type']for j in (2,3)]==['unresolved']*2
sys.path.insert(0,str(HAND/'duty-return'))
import collect_pairs as c
texts={i:(key,value) for i,key,value in read(c.branch.ARCHIVE/'tables/quest/031/StmBdg102_03185.json')['rows']}
assert '大本營' in texts[1][1] and '伊修加爾德' in texts[3][1] and '石之家' in texts[3][1]
def scene(i):return ops[f'OnScene{i:05}']
assert scene(4)==scene(9) and scene(4)[21][-1]=='YesNo'
assert any(key==scene(4)[22][-1] and '大本營' in label for key,label in texts.values())
assert scene(8)[1][-1]==texts[55][0] and '繼續' in texts[55][1] and scene(8)[15][:3]==('RETURN',3,2)
assert [tab[scene(7)[j][-1]]for j in (10,11,24)]==[7741252,7741251,1017682]
assert levels[7741252]==dict(Type=5,Object=0,Territory=418)
assert scene(2)[2][2]==70 and scene(2)[46][-1]=='YesNoQuestBattle' and tab[scene(2)[47][-1]]==5028
assert [(int(f[7:]),tab[r[i+1][3]])for f,r in ops.items()if f.startswith('OnScene')for i,x in enumerate(r)if x[3]=='PlayCutScene']==[(3,1887),(3,2123),(6,1889),(6,1890),(6,1891),(10,1892),(10,1893),(19,1894),(19,1895)]
a=scene(10)
assert [a[i][-1]for i in (0,8,44)]==['IsQuestCompleted','IsQuestCompleted','PlayStaffRoll']
assert [tab[a[j][-1]]for j in (1,9)]==[66738,66031] and a[45][2]==5
assert [a[i][:3]for i in (5,7,13,15,26,27)]==[('LOADK',3,1),('LOADK',3,0),('LOADK',4,1),('LOADK',4,0),('MOVE',9,3),('MOVE',10,4)]
assert [scene(18)[i][-1]for i in (45,54)]==['QuestReward','QuestCompleted']
assert t['GilReward']==0 and t['ExpFactor']==20 and t['Reward[0]']==27969 and t['ItemCountReward[0]']==1
plans=["            68721=>new Payout(0,20,[new(27969,1,false)],[]),\n"]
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
    new=new.replace(anchor,'        if (RequiemManaged(questId)) return Refuse("'+action+'",questId,"requiem-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","RequiemSettlement",body.replace("PaySun","PayRequiem"))
patch=walking.write_patch(HERE/"requiem.patch","EventRequiem",(HERE/"Rule.cs.in").read_text(encoding="utf8"))
stack=[WORK/p for p in read(WORK/'hw-base/67775-chain/verified.json')['patches']]+[guard,pay,patch]
progress='src/Reimagined.Runs/ClientQuests.cs'
anchor='    public BattleTransition.Event? ReturnChainWin { get; set; }'
before='    public SortedSet<long>? Credited { get; set; }\n    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]\n'+anchor+'\n'
after=before+'    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]\n    public string? RequiemHistory { get; set; }\n'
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
    seed=seed.replace('int prior,int level','int prior,int level,int flags=0').replace('log.Completed.Add(prior);','log.Completed.Add(prior); if((flags&1)!=0)log.Completed.Add(66738); if((flags&2)!=0)log.Completed.Add(66031);')
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes(seed.encode())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
print(result)
assert result['paid']==16 and result['denied']>=200 and result['paths']==16
record=dict(base=BASE,registered=False,live=False,synthetic=True,quest=68721,dispatch="OPEN",chosenScene=None,digest=digest,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
