from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="13e65b84"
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
(n,t,k,line,ref,ops,tab,seqs,digest),=short.sources([67894])
assert digest==read(HERE.parent/'67894-order/verified.json')['source']
assert k['requirements']['previous']==[67893] and k['level']==60 and not k['enabled']
assert [t[f'TodoParams[{i}].ToDoLocation[0]'] for i in range(4)]==[6493836,6685358,6685062,6532518]
assert (t['IssuerStart'],t['IssuerLocation'])==(1018043,6532740)
for slot,stage,npc,lv,area in [(7,1,1018044,6493836,156),(15,2,5020000,6685358,636),(18,2,1018044,6493836,156),
                              (19,3,1018045,6685062,636),(22,3,1018044,6493836,156),(23,255,1018046,6532518,132)]:
    assert t[f'QuestListenerParams[{slot}].Listener']==npc and t[f'QuestListenerParams[{slot}].ActorSpawnSeq']==stage
    assert levels[lv]==dict(Type=51 if slot==15 else 8,Object=0 if slot==15 else npc,Territory=area)
a=ops['IsAcceptEvent']
assert [a[i][-1] for i in (137,140,158,164,167,171,178,200)]==['SEQ_2','BASE_ID_TERRITORY_TYPE','ACTOR8','SEQ_3','ACTOR15','GetQuestUI8AL','GetQuestBitFlag8','ACTOR8']
assert all(a[j][:3]==('LOADBOOL',7,1) for j in (143,161,203))
sys.path.insert(0,str(HAND/'duty-return'))
import collect_pairs as c
texts={i:(key,value) for i,key,value in read(c.branch.ARCHIVE/'tables/quest/023/HeaVng103_02358.json')['rows']}
assert '歐米茄控制室' in texts[78][1] and '格里達尼亞' in texts[82][1]
assert '控制室' in texts[26][1] and '飛艇坪' in texts[27][1]
assert ops['OnScene00021']==ops['OnScene00025']
assert ops['OnScene00021'][-6][-1]==texts[78][0] and ops['OnScene00021'][-2][:3]==('RETURN',3,2)
assert ops['OnScene00022'][24][-1]==texts[82][0] and ops['OnScene00022'][30][-1]=='CancelEventScene'
assert [ops['OnScene00026'][i][-1]for i in (20,26)]==['QuestReward','QuestCompleted']
assert [tab[ops['OnScene00018'][i][-1]]for i in (17,26,35)]==[1310,1311,1298]
assert ops['OnScene00009'][45][-1]=='YesNoQuestBattle' and tab[ops['OnScene00009'][46][-1]]==5004
assert t['GilReward']==615 and t['ExpFactor']==20
assert [(t[f'Reward[{i}]'],t[f'ItemCountReward[{i}]'])for i in range(2)]==[(17627,1),(17628,1)]
plans=["            67894=>new Payout(615,20,[new(17627,1,false),new(17628,1,false)],[]),\n"]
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
    new=new.replace(anchor,'        if (OmegaManaged(questId)) return Refuse("'+action+'",questId,"omega-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","OmegaSettlement",body.replace("PaySun","PayOmega"))
patch=walking.write_patch(HERE/"omega.patch","EventOmega",(HERE/"Rule.cs.in").read_text(encoding="utf8"))
stack=[WORK/p for p in read(HERE.parent/'67775-chain/verified.json')['patches']]+[guard,pay,patch]
progress='src/Reimagined.Runs/ClientQuests.cs'
anchor='    public BattleTransition.Event? ReturnChainWin { get; set; }'
before='    public SortedSet<long>? Credited { get; set; }\n    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]\n'+anchor+'\n'
after=before+'    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]\n    public string? OmegaHistory { get; set; }\n'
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
assert result['paid']==3 and result['denied']>=200 and result['paths']==[0,21,25]
record=dict(base=BASE,registered=False,live=False,synthetic=True,quest=67894,dispatch="OPEN",chosenScene=None,digest=digest,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
