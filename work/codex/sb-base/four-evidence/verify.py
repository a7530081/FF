"""Read-only source cross-check. Only writes the adjacent evidence file."""
import math,struct
if not __debug__:raise RuntimeError('assertions required')
from pathlib import Path
import sys,json
here=Path(__file__).resolve().parent
h=here.parents[1]/"expansion-handoff"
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
  yield n,t,k,line,ref,fs,ops,tab,tx,seqs,src
audit=b.module(w/'sb-base/68060-intro')
records={}
for n,t,k,line,ref,fs,ops,tab,tx,seqs,src in sources([68006,68026,68061,68069]):

 assert not k["enabled"] and k["requirements"]["previous"]==[n-1]
 rewards=k['rewards']
 assert t['ExpFactor']==rewards['expFactor']==400 and t['GilReward']==rewards['gil']
 assert not rewards['systemRewards']
 opts=rewards['optionalItems']
 for i,r in enumerate(opts):
  assert (r['itemId'],r['count'],r['hq'])==tuple(t[f'{key}[{i}]'] for key in ['OptionalItemReward','OptionalItemCountReward','OptionalItemIsHQReward'])
 assert not t.get(f'OptionalItemReward[{len(opts)}]')
 assert len(rewards['items'])==int(n==68069)
 assert not t.get(f'Reward[{len(rewards["items"])}]')
 def slot(i):
  return tuple(t[f'QuestListenerParams[{i}].{key}'] for key in ('Listener','ActorSpawnSeq'))
 def row(level):
  l=u.native("Level",{level})[level]
  return (l['Type'],l['Object'],l['Territory'])
 d=records[n]=dict(line=line,sha256=src['sha256'],gil=t['GilReward'],options=[[o['itemId'],o['count'],o['hq']] for o in opts],targets=[],calls=[],open=['dispatch','live'])
 for step in k['steps']:
  for actor in step['targetEnpc']:
   level=actor['levelRow']
   if not level:
    assert (n,step['seq']) in [(68026,1),(68061,2)]
    continue
   assert row(level)==(8,actor['enpcBaseId'],actor['territoryId'])
   d['targets'].append([step['seq'],actor['enpcBaseId'],level,actor['territoryId']])
 for name in sorted(ops):
  if not name.startswith('OnScene'):continue
  for i,v in enumerate(ops[name]):
   if v[0]=='SELF' and v[3] in ('QuestOffer','QuestAccepted','Menu','CancelEventScene','PlayCutScene','QuestReward','QuestCompleted'):
    d['calls'].append([int(name[7:]),i,v[3]])
 assert [c[0] for c in d['calls'] if c[2] in ['QuestReward','QuestCompleted']]==[{68006:15,68026:19,68061:45,68069:22}[n]]*2
 if n==68026:
  name,buf,lvb,sets,layers=audit.area_layout(613)
  d['placements']=[]
  for i,npc,level in [(4,1019990,6836873),(5,1019991,6836876),(6,1019992,6836883)]:
   assert slot(i)==(npc,1) and row(level)==(8,npc,613)
   (layer,at),=[(l['name'],o['at']) for l in layers for o in l.get('objects',[]) if o['id']==level]
   assert layer=='QST_StmBda314' and (audit.local.u32(buf,at),audit.local.u32(buf,at+48))==(8,npc)
   l=u.native('Level',{level})[level]
   assert math.dist(struct.unpack_from('<3f',buf,at+12),[l[key] for key in 'XYZ'])<.002
   d['placements'].append([i,npc,level,layer,at])
  assert all(row(marker)==(51,0,613) for marker in (6843215,6843216))
  r=ops['GetTodoArgs']
  assert [r[i][3] for i in [13,16,21,24]]==['GetQuestUI8BH',0,'GetQuestUI8AL',0] and [r[i][2] for i in [16,24]]==[2,0]
  d['open']+=['scene-per-actor','AL-success','active-layer']
 if n==68061:
  assert ops['OnScene00001'][-4:]==[('LOADK',13,'QuestAccepted',0),('SELF',11,0,13),('CALL',11,2,1),('RETURN',0,1,0)]
  d['indirect']=[1,len(ops['OnScene00001'])-3,'QuestAccepted']
  assert [ops['IsAcceptEvent'][i][3] for i in (137,140)]==['SEQ_2','BASE_ID_TERRITORY_TYPE']
  assert slot(15)==(5020000,2) and row(6992862)==(51,0,682) and tab['TERRITORYTYPE0']==682
  d['open']+=['arrival-event','menu-result']
 if n==68069:
  assert slot(8)==(1020578,2) and slot(13)==(1020578,3)
  f,=rewards['items']
  assert (t['Reward[0]'],t['ItemCountReward[0]'])==(f['itemId'],f['count'])==(19817,1)
  assert 'hq' not in f
  d['fixed']=[19817,1,None]
  d['open']+=['fixed-quality','same-actor-reentry']
(here/'verified.json').write_text(json.dumps(records,indent=1)+'\n',encoding='utf8',newline='\n')
print(len(records),sum(len(d['targets']) for d in records.values()),sum(len(d['options']) for d in records.values()))
