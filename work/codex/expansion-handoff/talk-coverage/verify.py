"""Check replay coverage and scan local callback evidence for all 125 talk-only definitions."""
if not __debug__:raise RuntimeError("assertions required")
from collections import Counter
import math
from pathlib import Path
import sys,json
here=Path(__file__).resolve().parent
h=here.parent
w=h.parent
sys.path.insert(0,str(h/'duty-batch'))
import verify as b
read=b.read
a=b.module(h/'quest-reward-quality-audit')
q={k:v[1] for k,v in a.proposals().items()}
import gzip
m=b.module(w/'sb-base/68005-intro')
u=m.u
def sources(nums):
 tc=u.native("Quest",set(nums))
 seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
 meta=read(h/"objective-args/sources.json")
 with gzip.open(m.c.branch.ROUTES,"rt",encoding="utf8") as fd:
  refs={r["quest_id"]:(i,r) for i,s in enumerate(fd,1) if (r:=json.loads(s))["quest_id"] in tc}
 for n in nums:
  t=tc[n]; k=q[n]; line,ref=refs[n]
  src=meta[str(n)]
  path=(m.ARCH/src["raw"]).resolve()
  assert (m.ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
  raw=path.read_bytes()
  assert m.sha256(raw).hexdigest()==src["sha256"] in ref["callback_source_hashes"]
  fs=m.registered(raw)
  ops={k:u.instructions(f) for k,f in fs.items()}
  tab=u.params(t,"QuestParams",50,"ScriptArg")
  tx=None
  yield n,t,k,line,ref,fs,ops,tab,tx,seqs

prior=read(h/'returns-737/verified.json')
rows=prior['rows']
index={r['id']:r for r in rows}
assert len(index)==len(rows)==737 and index.keys()==q.keys()
suites={}
links={}
for folder in ["hw-base/eleven-talks","sb-base/fourteen-talks","expansion-handoff/fifteen-talks"]:
 d=read(w/folder/"verified.json")
 assert d['synthetic'] and not d['live'] and not d['registered']
 assert all((w/p).is_file() for p in d['patches'])
 plans=d['plans']
 result=d['result']
 expected=0
 for p in plans:
  n=p['Id']
  assert n not in links and index[n]['group']=='single'
  assert sorted(set(s['Stage'] for s in p['Steps']))==[0,1,255]==[s['seq'] for s in q[n]['steps']]
  assert p['Gil']==q[n]['rewards']['gil'] and p['Prior']==q[n]['requirements']['previous'][0]
  assert {s['Actor']['Npc'] for s in p['Steps'] if s['Stage']==1}=={a['enpcBaseId'] for a in q[n]['steps'][1]['targetEnpc']}
  assert [(x['Id'],x['Count'],x['Hq']) for x in p['Options']]==[(x['itemId'],x['count'],x['hq']) for x in q[n]['rewards']['optionalItems']]
  expected+=math.factorial(len(p['Steps'])-2)*max(1,len(p['Options']))*max(1,max(s.get('Menu',0) for s in p['Steps']))
  links[n]=folder
 assert result['paid']==expected and result['checks']>result['denied']>0
 suites[folder]=result
assert len(links)==40 and set(links)=={r['id'] for r in rows if r.get('group')=='single'}
queues=[r['id'] for r in rows if r.get('group') in ('single','talk')]
assert len(queues)==125
signals={}
for n,t,k,line,ref,fs,ops,tab,tx,seqs in sources(queues):
 row=index[n]
 assert not k['enabled'] and k['name']==row['name']
 tags={x:v for x,v in tab.items() if x.startswith(('QUESTBATTLE','ITEM','EOBJECT'))}
 calls=[]
 for name,r in ops.items():
  for pc,v in enumerate(r):
   token=v[2] if v[0]=='LOADK' else v[3]
   if token in ('YesNoQuestBattle','NpcTrade','CancelNpcTrade','SetNpcTradeItem','IsQuestEffect','Menu','YesNo','QuestCompleted','QuestReward') or token in tags:
    calls.append([name,pc,token])
 qb=[]
 for x,v in tags.items():
  if not x.startswith('QUESTBATTLE'):continue
  battle=u.native('QuestBattle',{v})[v]
  assert battle['Quest']==n
  qb.append([v,battle['LevelSync'],battle['TimeLimit']])
 if n in links:
  row.update(status='pending' if n==69174 else 'paid',reference=links[n],gap='battle' if n==69174 else None)
  assert bool(qb)==(n==69174)
 signals[n]=dict(line=line,sha=ref['callback_source_hashes'],params=tags,calls=calls,battles=qb)
counts=Counter(x['status'] for x in rows)
assert counts==dict(full=46,end=5,open=11,paid=90,pending=7,queued=578)
remaining=[r for r in rows if r['status']=='queued']
groups=Counter(r['group'] for r in remaining)
assert groups==dict(talk=85,object=64,unknown=299,mixed=130)
lines=['# 多段交談 85 件','','依前次站序排列。參數與回呼只作核對線索，不能據此推定必經。QB 另核 QuestBattle 反向引用，依序列編號、同步等級與時限欄。交易欄只計 NpcTrade。','','|版本|站|任務|交談段數|QB|交易|物件或物品參數|需另查|','|---|---:|---|---:|---|---:|---|---|']
for r in remaining:
 if r['group']!='talk':continue
 n=r['id'];s=signals[n]
 lines.append('|{}|{}|{} {}|{}|{}|{}|{}|{}|'.format(r['era'],r['station'],n,r['name'],len(r['steps'])-2,
  ', '.join('/'.join(map(str,g)) for g in s['battles']),sum(c[2]=='NpcTrade' for c in s['calls']),
  ', '.join(str(v) for k,v in s['params'].items() if not k.startswith('QUESTBATTLE')),', '.join(r['flags'])))
(here/'queue.md').write_text('\n'.join(lines)+'\n',encoding='utf8',newline='\n')
(here/'verified.json').write_text(json.dumps(dict(base='7440a2d',counts=counts,groups=groups,suites=suites,rows=rows,signals=signals,live=False,registered=False),ensure_ascii=False,indent=1)+'\n',encoding='utf8',newline='\n')
print(counts,groups)
print([(n,s['battles'],[c for c in s['calls'] if c[2] in ('NpcTrade','YesNoQuestBattle')]) for n,s in signals.items() if s['battles'] or any(c[2]=='NpcTrade' for c in s['calls'])])
