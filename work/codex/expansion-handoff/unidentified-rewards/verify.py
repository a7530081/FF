from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE='8cb861e9'
if not __debug__:raise ValueError()
sys.path.insert(0,str(WORK/'hw-base/67153-service'))
import walking
from walking import driver,batch
H=HERE.parent
def read(s):return json.loads((H/s).read_text(encoding='utf8'))
y=read('two-entry-gates/quest-status.json')
rows={r['id']:r for era in ['hw','sb','shb','ew','dt']for r in read('snow-e27/'+era+'-quest-status.json')}
for d in y['delta']:rows[d['id']].update(d)
short=batch.module(H/'short-main')
data=short.u.native('Emote',None)
import sys;sys.path.insert(0,str(WORK/'systems/solo-round2'));import native
fields=[(kind,i,f'{kind}Reward[{i}]',f'{kind}ItemCountReward[{i}]' if not kind else f'OptionalItemCountReward[{i}]')for kind,width in [('',7),('OptionalItem',5)]for i in range(width)]
e=native.rows('Quest',['ItemRewardType','EmoteReward']+[x for _,_,a,b in fields for x in (a,b)])
ghost=[(i,kind,slot,q[b])for i,q in e.items() if q['ItemRewardType']==1 for kind,slot,a,b in fields if not q[a] and q[b]]

assert len(e)==5417 and len(rows)==737
assert sorted(ghost)==[(68612,'',0,1),(68838,'',0,1),(69502,'',0,1),(69601,'OptionalItem',4,2)]
targets={i for i,*_ in ghost if i in rows}
assert targets=={68612,68838,69601}
assert [i for i,q in e.items() if q['EmoteReward']==183]==[68612]
assert (data[183]['Column23'],data[183]['Column0'])==(68612,'表情：思索')
emotes=[dict(quest=i,id=q['EmoteReward'],back=data.get(q['EmoteReward'],{}).get('Column23')) for i,q in e.items() if i in rows and q['EmoteReward']]
assert len(emotes)==8 and sum(row['quest']==row['back']for row in emotes)==6
sources=[]
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(sorted(targets)):
    assert not k['enabled'] and rows[n]['status']=='paid' and not k['rewards']['items']
    scene,a,b,gil={68612:(11,108,114,2000),68838:(23,833,839,1026),69601:(21,1039,1045,0)}[n]
    assert t['GilReward']==gil and [ops[f'OnScene{scene:05d}'][j][3]for j in (a,b)]==['QuestReward','QuestCompleted']
    assert [(r['itemId'],r['count'],r['hq'])for r in k['rewards']['optionalItems']]==([(i,3,True)for i in [31904,31900,31902,31907]] if n==69601 else [])
    assert not k['rewards']['systemRewards'] and t['EmoteReward']==(183 if n==68612 else 0)
    sources.append(dict(id=n,name=k['name'],reference=rows[n]['reference'],digest=digest,scene=scene,reward=a,completed=b,status='OPEN'))
assert len(sources)==3
patch=walking.write_patch(HERE/'review.patch','RewardSlotReview',(HERE/'Rule.cs.in').read_text(encoding='utf8'))
result=driver.replay(HERE,BASE,[patch],lambda tree:None)
assert result['matched']==6 and result['denied']==88,result
record=dict(base=BASE,live=False,registered=False,synthetic=True,patches=[patch.relative_to(WORK).as_posix()],result=result,unassigned=ghost,emotes=emotes,sources=sources)
(HERE/'verified.json').write_bytes((json.dumps(record,ensure_ascii=False,indent=2)+'\n').encode())
print(result)
