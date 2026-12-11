import json,sys
job=sys.argv[1]; maxl=int(sys.argv[2]); minl=int(sys.argv[3]) if len(sys.argv)>3 else 0
d=json.load(open('data/jobs/generated/%s/actions.json'%job,encoding='utf-8'))['actions']
for a in sorted(d,key=lambda a:a['sheet']['unlockLevel'] or 0):
  s=a['sheet']; u=s['unlockLevel'] or 0
  if u>maxl or u<minl or a['flags'].get('limitBreakTier'): continue
  b=[x for x in a['parsed']['levelBrackets'] if x['fromLevel']<=maxl]
  vals=';'.join('%d:%s'%(x['fromLevel'],','.join('%s=%s'%(k,(v['value'] if isinstance(v,dict) else v)) for k,v in (x.get('values') or {}).items())) for x in b)
  txt=(b[-1]['text'] if b else '').replace('\n',' ')[:150]
  cp=s.get('comboPredecessor') or {}
  cost=s.get('primaryCost') or {}
  print(a['id'],'L%d'%u,a['owner'].get('abbr'),'GCD' if s['gcd'] else 'oGCD','cast=%s'%s['castSeconds'],'rc=%s'%s['recastSeconds'],'cdg=%s'%s['cooldownGroup'],'ch=%s'%s['maxCharges'],'rng=%s'%s['rangeMeters'],'er=%s'%s['effectRangeMeters'],'ct=%s'%s['castType'],'combo=%s'%cp.get('id'),'pc=%s'%s['preservesCombo'],'cost=%s/%s'%(cost.get('type'),cost.get('value')),'|',a['name'],'|',vals,'|',txt)
