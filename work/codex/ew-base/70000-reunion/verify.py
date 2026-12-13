"""Offline replay, fresh TC evidence; no runtime registration."""
from pathlib import Path
import json,sys,shutil,hashlib
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/'expansion-handoff'
sys.path.insert(0,str(HAND/'duty-batch'))
import verify as b
from verify import scope,read,driver
BASE='78d06600'
scope.BASE=scope.full.BASE=BASE
import runpy
m=runpy.run_path(str(HERE.parent/'70000-follow/verify.py'))
src=m['src']
m['evidence']()
q=src.native('Quest',{70000})[70000]
t=src.params(q,'QuestParams',50,'ScriptArg')
ops=m['registered']((m['c'].branch.ARCHIVE/read(HAND/'objective-args/sources.json')['70000']['raw']).read_bytes())
levels=[q[f'TodoParams[6].ToDoLocation[{i}]'] for i in range(8)]
assert levels==[8961345,8961346,8961347,8961348,8961350,8961351,8961353,8961354]
assert q['TodoParams[7].ToDoLocation[0]']==8962245
places=src.native('Level',set(levels+[8962245]),{'Object','Type','Territory'})
names=m['native']('ENpcResident',['Singular'],set(range(1041181,1041190)))
people=[]
for i,lid in enumerate(levels+[8962245]):
    npc=t[f'ACTOR{11+i}']
    assert npc==1041181+i and places[lid]==dict(Object=npc,Type=8,Territory=351)
    for slot,stage in [(18+i,7),(28+i if i<8 else 27,255)]:
        p=f'QuestListenerParams[{slot}].'
        assert q[p+'Listener']==npc and q[p+'ActorSpawnSeq']==stage
    if i==8:break
    a=239+i*6
    bpc=173+i*21
    assert ops['IsAcceptEvent'][a:a+5]==[('GETTABLE',7,0,f'ACTOR{11+i}'),('EQ',0,3,7),('JMP',0,a+6,0),('LOADBOOL',7,1,0),('RETURN',7,2,0)]
    branch=ops['IsAnnounce'][bpc:bpc+21]
    assert [branch[j][3] for j in (0,4,11)]==[f'ACTOR{11+i}','GetQuestUI8AL','GetQuestBitFlag8']
    assert branch[3]==('LOADK',7,8,0) and branch[13]==('LOADK',12,i+1,0)
    people.append(dict(npc=npc,name=names[npc]['Singular'],slot=i+18,level=lid,bit=i+1,accept=a,announce=bpc,sceneHint=20+i*2))
assert t['QST_COMP_CHK_00']==68693 and [t[x[3]] for x in ops['OnScene00019'] if str(x[3]).startswith('CUTSCENE')]==[2726,2727,2728,2799,2803,2729]
for i,label in enumerate(['ALPHINAUD','ALISAIE','THANCRED','URIANGER','YSHTOLA','GRAHATIA','ESTINIEN','KRILE','TATARU']):
    keys=[next(x[3] for x in ops[f'OnScene{j:05}'] if str(x[3]).startswith('TEXT_')) for j in (20+2*i,21+2*i)]
    assert all(key.startswith('TEXT_AKTKMG115_04464_'+label+'_') for key in keys)
    if i<8:people[i]['textHints']=keys
items=m['native']('Item',['Name','CanBeHq'],{36002,35989,36370,36371})
assert len(items)==4 and all(x['CanBeHq'] is False for x in items.values())
r=ops['OnScene00037']
assert r[76][3]=='QuestReward' and r[81]==('JMP',0,98,0) and r[82][3]=='QuestCompleted'
assert q['GilReward']==5000 and [q[f'Reward[{i}]'] for i in range(4)]==[36002,35989,36370,36371]
assert all(q[f'ItemCountReward[{i}]']==1 for i in range(4))
sys.path.insert(0,str(WORK/'hw-base/67153-service'))
import walking
patch=walking.write_patch(HERE/'reunion.patch','Reunion',(HERE/'Reunion.cs.in').read_text(encoding='utf8'))
stack=[WORK/p for p in read(HAND/'direct-start/verified.json')['patches']]+[patch]
def setup(tree):
    assert scope.extract(tree)==read(HAND/'duty-service/scope.json')
    qdef,=[v for v in read(tree/driver.BOOK/'complete.json')['quests'] if v['questId']==70000]
    todo,=qdef['steps'][7]['todos']
    assert todo['qty']==8 and todo['counter'] is None
    path=tree/'src/Reimagined.Runs'
    shutil.copyfile(HAND/'duty-finish/Fixture.cs.in',path/'Fixture.cs')
    (path/'TestAccess.cs').write_text('[assembly:System.Runtime.CompilerServices.InternalsVisibleTo("probe")]',encoding='utf8')
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/'contact-settlement').extra())
print(result)
assert result['permutations']==40320 and result['denied']>=200
record=dict(base=BASE,live=False,registered=False,synthetic=True,soloVictory='OPEN',dispatch='OPEN',people=people,items=items,
            patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
(HERE/'verified.json').write_bytes((json.dumps(record,indent=2,ensure_ascii=False)+'\n').encode())
