from pathlib import Path
import sys,json,types,copy,hashlib,os,subprocess,time
O=Path(__file__).resolve().parent;R=O.parents[2];W=O/'wt';F='work/original-client-run/test_event_flow.py'
if len(sys.argv)>1 and sys.argv[1]=='replay03':
 snap=json.loads((O/'out/snapshot-03.local.json').read_text(encoding='utf-8'));sys.path.insert(0,str(W/'work/original-client-run'))
 module=types.ModuleType('event_flow');module.__file__=str(W/'work/original-client-run/event_flow.py');sys.modules['event_flow']=module
 exec(compile(snap['work/original-client-run/event_flow.py'],module.__file__,'exec'),module.__dict__)
 load=module.load_json;path=(W/'data/original-client/quests/playable.json').resolve();doc=json.loads(snap['data/original-client/quests/playable.json'])
 module.load_json=lambda p:copy.deepcopy(doc) if Path(p).resolve()==path else load(p)
 exec(compile(snap[F],str(W/F),'exec'),{'__name__':'__main__','__file__':str(W/F)})
 raise SystemExit(0)
while not (O/'04-golden-hashes.json').is_file():time.sleep(2)
print('04 all suites ended; replay corrected03 then04 front counter checks',flush=True)
env=os.environ.copy();tmp=O/'tmp/counter-recheck';tmp.mkdir(parents=True,exist_ok=True);env.update(PYTHONIOENCODING='utf-8',PYTHONDONTWRITEBYTECODE='1',TEMP=str(tmp),TMP=str(tmp));py=R/'work/original-client-study/venv/Scripts/python.exe'
for label,cmd in [('03',[py,'-B',Path(__file__),'replay03']),('04',[py,'-B',W/F])]:
 p=subprocess.run([str(x) for x in cmd],cwd=W/'work/original-client-run',env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);txt=p.stdout.decode('utf-8',errors='replace');(O/(label+'-counter-recheck.local.log')).write_text(txt,encoding='utf-8')
 snap=json.loads((O/'out'/('snapshot-'+label+'.local.json')).read_text(encoding='utf-8'));result={'name':'test_event_flow','exit':p.returncode,'summary':[x for x in txt.splitlines() if x.startswith('FAIL ') or 'passed,' in x][-8:],'source_sha256_lf':hashlib.sha256(snap[F].encode()).hexdigest(),'fixture':'03 exact event_flow and playable snapshots; other unchanged files from tested worktree' if label=='03' else 'actual04 worktree'}
 (O/(label+'-counter-recheck.json')).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(result,ensure_ascii=False),flush=True)
 if p.returncode:raise SystemExit(p.returncode)
 file=O/(label+'-results.json');rows=json.loads(file.read_text(encoding='utf-8'));backup=O/(label+'-before-counter-results.json')
 if not backup.exists():backup.write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
 file.write_text(json.dumps([result if r['name']=='test_event_flow' else r for r in rows],ensure_ascii=False,indent=2),encoding='utf-8')
print('Counter replay DONE',flush=True)
