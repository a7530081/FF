from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE='36e4d386'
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
e=native.rows('Quest',['EmoteReward'])
expected={67775:(122,306),67777:(121,305),68016:(154,68016),68498:(166,68498),68558:(172,68558),68612:(183,68612),68684:(190,68684),69602:(231,69602)}
assert len(e)==5417 and len(rows)==737 and len(data)==321
assert {i:(v,data[v]['Column23']) for i,q in e.items() if i in rows and (v:=q['EmoteReward'])}==expected
sources=[]
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(sorted(expected)):
    v,key=expected[n]
    assert not k['enabled'] and not k['rewards']['systemRewards'] and t['EmoteReward']==v
    sites=[(a,j,b[3])for a,values in ops.items()for j,b in enumerate(values)if b[3] in ('QuestReward','QuestCompleted')]
    if n==69602:assert not sites
    else:
        assert len(sites)==2 and sites[0][0]==sites[1][0] and [s[2]for s in sites]==['QuestReward','QuestCompleted']
    sources.append(dict(id=n,name=k['name'],emote=v,label=data[v]['Column0'],key=key,kind='quest' if key==n else 'link',sites=sites,reference=rows[n]['reference'],digest=digest,status='OPEN'))
assert len(sources)==8
patch=walking.write_patch(HERE/'eligibility.patch','EmoteEligibility',(HERE/'Rule.cs.in').read_text(encoding='utf8'))
result=driver.replay(HERE,BASE,[patch],lambda tree:None)
assert result['matched']==8 and result['denied']==136,result
record=dict(base=BASE,live=False,registered=False,synthetic=True,patches=[patch.relative_to(WORK).as_posix()],result=result,sources=sources)
(HERE/'verified.json').write_bytes((json.dumps(record,ensure_ascii=False,indent=2)+'\n').encode())
print(result)
