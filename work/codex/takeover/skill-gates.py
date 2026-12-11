from pathlib import Path
import json,re,sys
O=Path(__file__).resolve().parent;R=O.parents[2]
gates=json.loads((R/'work/codex/lookups/01-unlocks.json').read_text(encoding='utf-8'))['quests']
def calc(label):
 d=json.loads((O/'out'/('snapshot-'+label+'.local.json')).read_text(encoding='utf-8'));cat=json.loads(d['data/original-client/quests/playable.json']);cs=d['src/Reimagined.Runs/ClientQuests.cs'];caps=set(re.findall(r'"([a-z-]+)"',re.search(r'FrontServedCapabilities\s*=\s*new HashSet<string>\([^)]*\)\s*\{([^}]*)\}',cs).group(1)));qs={q['questId']:q for q in cat['quests']};aliases={int(k):v for k,v in cat.get('aliases',{}).items()}
 def visit(i,memo):
  if i in memo:return memo[i]
  memo[i]=False;q=qs.get(i)
  if not q or not set(q.get('capabilities',[]))<=caps:return False
  p=q['requirements']['previous']
  def prev(x):return visit(x,memo) or any(visit(a,memo) for a in aliases.get(x,[]))
  memo[i]=(not p or (any(prev(x) for x in p) if q['requirements'].get('previousJoin')=='any' else all(prev(x) for x in p)));return memo[i]
 return {'caps':sorted(caps),'listed':len(qs),'reachable_ids':[i for i in qs if visit(i,{})],'reachable_skill_gates':[q for q in gates if visit(q['questId'],{})]}
labels=[l for l in ['00','01','02','03','04'] if (O/'out'/('snapshot-'+l+'.local.json')).exists()];res={l:calc(l) for l in labels};base={q['questId'] for q in res['00']['reachable_skill_gates']}
for l,v in res.items():v['newly_reachable_skill_gates']=[q for q in v['reachable_skill_gates'] if q['questId'] not in base]
(O/'skill-gates.json').write_text(json.dumps({'evidence':'MEASURED-static inputs; exact recursive predicate transcribed from ClientQuests.Reachable, no live route test','source':['src/Reimagined.Runs/ClientQuests.cs:95-106','src/Reimagined.Runs/RunService.cs:927-936','work/codex/lookups/01-unlocks.json'],'scope_gates':len(gates),'layers':res},ensure_ascii=False,indent=2),encoding='utf-8');print({l:(v['listed'],len(v['reachable_ids']),len(v['newly_reachable_skill_gates'])) for l,v in res.items()})
