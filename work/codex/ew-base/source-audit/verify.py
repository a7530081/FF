from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
assert Path.cwd().resolve()==WORK.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
short=b.module(HAND/"short-main")
sys.path.insert(0,str(WORK/'systems/solo-round2'))
import native
lv=native.rows('Level',['Object','Territory','Type'])
items={x['id']for x in json.loads(Path("data/original-client/items/items.json").read_bytes())["rows"]}
from collections import Counter
base=json.loads((WORK/'shb-base/terminal-69596/quest-status.json').read_bytes())
queue=json.loads((WORK/'sb-base/last-coverage/queue.json').read_bytes())
nums=queue[queue.index(69894):]
assert len(nums)==len(set(nums))==base['counts']['queued']==144
assert not set(nums)&{s['id'] for s in base['delta'] if s['status']!='queued'}
from collections import defaultdict
index=defaultdict(list)
for i,v in lv.items():
 if v['Object'] and v['Type'] in (8,45):
  index[v['Object'],v['Type']].append(i)
out=[]
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(nums):
 assert k['questId']==ref['quest_id']==n and not k['enabled']
 problems=[]
 if k['name']!=ref['name_tc']:problems.append(['name'])
 prev=[t[f'PreviousQuest[{i}]'] for i in range(3) if t[f'PreviousQuest[{i}]']]
 targets=0
 areas=0
 for step in k['steps']:
  for a in step['areaRows']:
   for i in a['rows']:
    areas+=1
    if i not in lv:problems.append(['area',step['seq'],i])
  for field,key,kind in [('targetEnpc','enpcBaseId',8),('targetEobj','eobjId',45)]:
   for x in step[field]:
    targets+=1
    i=x.get('levelRow')
    if i not in lv:
     terr=x.get('territoryId')
     ids=sorted(j for j in index[x[key],kind] if not terr or lv[j]['Territory']==terr)
     problems.append(['missing' if not ids else 'multiple' if len(ids)>1 else 'single',step['seq'],x[key],i,terr,kind,len(ids),ids[:5]])
    else:
     v=lv[i]
     for attr,expected in [('Object',x[key]),('Type',kind),('Territory',x.get('territoryId'))]:
      if expected is not None and v[attr]!=expected:problems.append([attr,step['seq'],i,expected,v[attr]])
 for category in ('items','optionalItems'):
  for x in k['rewards'][category]:
   if x['itemId'] not in items:problems.append([category,x['itemId']])
 out.append(dict(id=n,expansion=ref['expansion'],previous=prev,join=t['PreviousQuestJoin'],routeLine=line,sha256=digest,targets=targets,areas=areas,issues=problems))
assert [x['id'] for x in out]==nums
stats=dict(quests=len(out),byExpansion=dict(Counter(str(x['expansion']) for x in out)),targetRefs=sum(x['targets'] for x in out),areaRefs=sum(x['areas'] for x in out),flagged=sum(bool(x['issues'])for x in out),issues=dict(Counter(p[0]for x in out for p in x['issues'])))
print(stats)
print([(x['id'],x['previous'],x['issues'][:1])for x in out[:3]])

assert [x['previous'] for x in out[:3]]==[[69893],[69895],[69896]]
assert [(x['id'],p[2]) for x in out for p in x['issues'] if p[0]=='Type']==[(69991,8961513)]
_,_,record,_,_,_,args,_,_=next(short.sources([69991]))
end=next(x for x in record['steps'] if x['seq']==255)
for field,key in [('targetEnpc','enpcBaseId'),('targetEobj','eobjId')]:
 assert any(x[key]==args['EOBJECT1']==2012429 and x['levelRow']==8961513 for x in end[field])
assert lv[8961513]==dict(Object=2012429,Territory=960,Type=45)
native_items=native.rows('Item',['Name'])
absent=[p[1] for x in out for p in x['issues'] if p[0]=='optionalItems']
assert sorted(absent)==list(range(38076,38081)) and all(i in native_items for i in absent)
assert stats['issues']=={'missing':12,'single':163,'Type':1,'optionalItems':5}
assert all(not p[4] for x in out for p in x['issues'] if len(p)==8)
result=dict(enabled=False,stats=stats,nativeOnlyItems=absent,rows=out)
dest=HERE/'audit.json'
if sys.argv[1:]==['--export']:
 dest.write_bytes((json.dumps(result,ensure_ascii=False,indent=1)+'\n').encode())
elif sys.argv[1:]:
 raise SystemExit('expected no arguments or --export')
assert json.loads(dest.read_bytes())==result
print('Source audit OK')
