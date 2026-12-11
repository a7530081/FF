from pathlib import Path
import json,ast,subprocess
O=Path(__file__).resolve().parent;R=O.parents[2];snap=O/'replay';tool=snap/'work/e25d/tools/build_playable_e25d.py';tree=ast.parse(tool.read_text(encoding='utf-8'));nodes=[n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id in ['BLOCKED_COUNTERS','KCOUNT'] for t in n.targets)];assert len(nodes)==2
proposal=json.loads((O/'counter-proposal.json').read_text(encoding='utf-8'));ctx={'KB':{'counters':[{'questId':65824,'seq':1,'todoIndex':0,'var':'UI8AL','max':2},{'questId':65843,'seq':1,'todoIndex':0,'var':'UI8AL','max':4},{'questId':65797,'seq':1,'todoIndex':0,'var':'UI8AL','max':2}],'blockedCounters':proposal['blockedCounters']}}
exec(compile(ast.Module(body=nodes,type_ignores=[]),str(tool),'exec'),ctx)
assert set(ctx['KCOUNT'])=={(65797,1,0)};checks=1
before=json.loads((O/'out/before/definitions.json').read_text(encoding='utf-8'));after=json.loads((O/'out/after/definitions.json').read_text(encoding='utf-8'));b={q['questId']:q for q in before['quests']};a={q['questId']:q for q in after['quests']};assert a.keys()==b.keys();checks+=1
for q in b:
 if q not in [65824,65843]:assert a[q]==b[q],q
checks+=1
for q in [65824,65843]:assert any(x.startswith('counter policy OPEN') for x in a[q]['gates']);assert b[q]['gates'];checks+=1
rec=json.loads((O/'recalculation.json').read_text(encoding='utf-8'));assert all(v==0 for v in rec['delta'].values()) and rec['same_candidate_ids'];checks+=1
assert not proposal['bindings'] and not proposal['counters'];checks+=1
cand=json.loads((O/'candidates.json').read_text(encoding='utf-8'));assert cand['count']==59 and cand['summary']['native_names_unchanged'];assert [(x['questId'],x['seq'],x['bnpcBaseId'],x['level']['Object']) for x in cand['rows'] if not x['level_object_matches_base']]==[(65855,3,9,12),(65855,4,9,12),(65855,5,9,12)];checks+=1
G=['git','-c','safe.directory='+R.as_posix(),'-C',str(R)];p=subprocess.run(G+['apply','--reverse','--check','--directory=work/codex/kill-binding/replay',str(O/'counter-policy.patch')],stdout=subprocess.PIPE,stderr=subprocess.STDOUT);assert p.returncode==0,p.stdout.decode(errors='replace');checks+=1
result={'tier':'MEASURED-static','status':'PASS','checks':checks,'scope':'two blocked counters ignored even if plain UI8 overlay is supplied; ordinary counter retained; only two definition gates differ; unchanged selection sets; native-name/Level mismatch assertions; reverse apply check in Codex snapshot','network':'none','state':'not accessed'};(O/'validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(result,ensure_ascii=True))
