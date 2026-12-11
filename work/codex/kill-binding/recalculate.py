from pathlib import Path
import json,difflib,subprocess,os,hashlib
O=Path(__file__).resolve().parent;R=O.parents[2];snap=O/'replay';base=json.loads((O/'base.json').read_text())['base'];G=['git','-c','safe.directory='+R.as_posix(),'-C',str(R)];py=R/'work/original-client-study/venv/Scripts/python.exe';out=O/'out';out.mkdir(exist_ok=True);baseline=out/'before';after=out/'after';assert not baseline.exists() and not after.exists(),'new output directories required'
rel='work/e25d/tools/build_playable_e25d.py';tool=snap/rel;original=tool.read_text(encoding='utf-8');assert original==subprocess.check_output(G+['show',base+':'+rel]).decode('utf-8')
# Audited source: only OUT.mkdir and seven OUT JSON writes; no imports with side effects, sockets or state.
def run(label):
 env=os.environ.copy();env['PYTHONDONTWRITEBYTECODE']='1';c=subprocess.run([str(py),'-B',str(tool),str(out/label)],env=env,cwd=snap,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(O/(label+'.local.log')).write_bytes(c.stdout);assert c.returncode==0,c.stdout.decode(errors='replace')[-2500:]
run('before')
proposal={'schema':'e25c-kill-bindings/1','generatedBy':'work/codex/kill-binding/counter-proposal.json','bindings':[],'counters':[],'blockedCounters':[{'questId':65824,'seq':1,'todoIndex':0,'reason':'native ToDo qty 1 is a talk+battle objective; historical server UI8AL=2 counts two Level members, not a proven TC ToDo counter','label':'OPEN','evidence':'records.json 65824 steps seq1; Sapphire ClsGla101.cpp:102-135 (REF); local Lua isTodoChecked has no UI8 expression'},{'questId':65843,'seq':1,'todoIndex':0,'reason':'native ToDo qty 0 with EObj interaction; reference chains Enemy0 -> Enemy1/2, hidden UI8AL>=4 and UI8BH flag; no proven plain TC counter','label':'OPEN','evidence':'records.json 65843 steps seq1; Sapphire SubWil064.cpp:84-112,146-161 (REF); local Lua isTodoChecked has no UI8 expression'}],'note':'No new name/threshold is adopted. blockedCounters is a proposed builder guard, not new gameplay support.'}
(O/'counter-proposal.json').write_text(json.dumps(proposal,ensure_ascii=False,indent=1),encoding='utf-8')
kbpath=snap/'data/original-client/quests/kill-bindings.json';kb_original=kbpath.read_text(encoding='utf-8');kb=json.loads(kb_original);kb['blockedCounters']=proposal['blockedCounters'];kb_text=json.dumps(kb,ensure_ascii=False,indent=1)+'\n';kbpath.write_text(kb_text,encoding='utf-8')
needle='KCOUNT = {(c["questId"], c["seq"], c["todoIndex"]): c for c in KB["counters"] if c.get("var")}';assert needle in original
repl='''# Codex proposal: explicit unresolved server counters may not become ordinary ToDo credit.
BLOCKED_COUNTERS = {(c["questId"], c["seq"], c["todoIndex"]): c["reason"] for c in KB.get("blockedCounters", [])}
KCOUNT = {(c["questId"], c["seq"], c["todoIndex"]): c for c in KB["counters"]
          if c.get("var") and (c["questId"], c["seq"], c["todoIndex"]) not in BLOCKED_COUNTERS}'''
changed=original.replace(needle,repl);needle2='def evaluate(qid, r, sd):\n    why = []\n    caps = set()';repl2='''def evaluate(qid, r, sd):
    why = ["counter policy OPEN at seq %s ToDo %s: %s" % (seq, todo, reason)
           for (quest, seq, todo), reason in BLOCKED_COUNTERS.items()
           if quest == qid and any(st.get("seq") == seq for st in r["steps"])]
    caps = set()''';assert needle2 in changed;changed=changed.replace(needle2,repl2);tool.write_text(changed,encoding='utf-8',newline='\n')
patch=''.join(difflib.unified_diff(original.splitlines(True),changed.splitlines(True),fromfile='a/'+rel,tofile='b/'+rel));krel='data/original-client/quests/kill-bindings.json';patch+=''.join(difflib.unified_diff(kb_original.splitlines(True),kb_text.splitlines(True),fromfile='a/'+krel,tofile='b/'+krel));(O/'counter-policy.patch').write_text(patch,encoding='utf-8',newline='\n')
import runpy
runpy.run_path(str(O/'refresh-patch.py'),run_name='__main__')
run('after')
def counts(label):
 path=out/label;play=json.loads((path/'playable.json').read_text(encoding='utf-8'));ready=json.loads((path/'data-ready.json').read_text(encoding='utf-8'));defs=json.loads((path/'definitions.json').read_text(encoding='utf-8'));blocked=json.loads((path/'playable-blocked.json').read_text(encoding='utf-8'));return {'playable':len(play['quests']),'data_ready_unlisted':ready['count'],'data_gate_passing_total':sum(not q.get('gates') for q in defs['quests'] if not q.get('definitionError')),'blocked':blocked['count'],'ids':{'playable':[q['questId'] for q in play['quests']],'data_ready_unlisted':[q['questId'] for q in ready['quests']]},'counter_quests':[q for q in blocked['blocked'] if q['questId'] in [65824,65843]]}
b=counts('before');a=counts('after');delta={k:a[k]-b[k] for k in ['playable','data_ready_unlisted','data_gate_passing_total','blocked']};result={'tier':'MEASURED-static generated selection; not a client run','base':base,'tool':rel,'baseline':b,'proposal':a,'delta':delta,'same_candidate_ids':a['ids']==b['ids'],'new_bindings':0,'adopted_counters':0,'guarded_counter_quests':2,'generator_write_audit':{'all_writes':'explicit OUT subdirectory only','line_ranges':'57-58,476-496','no_state':True,'no_listeners':True}}
(O/'recalculation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print('before', {k:v for k,v in b.items() if isinstance(v,int)});print('after',{k:v for k,v in a.items() if isinstance(v,int)});print('delta',delta)
