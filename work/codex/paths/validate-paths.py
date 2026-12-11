from pathlib import Path
import subprocess,json,ast,re
O=Path('work/codex/paths').resolve();R=O.parents[2];g=['git','-c','safe.directory='+R.as_posix(),'-C',str(R)];checks=[]
for name in ['relocatable-paths.patch','local-quest-data.patch']:
 c=subprocess.run(g+['apply','--check','--directory=work/codex/paths/before',str(O/name)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
 checks.append({'patch':name,'exit':c.returncode,'applied':False,'scope':'Codex before snapshot only','detail':c.stdout.decode('utf-8',errors='replace')});assert c.returncode==0,checks[-1]
sh=Path('C:/Program Files/Git/bin/sh.exe')
for name in ['work/original-front-build.sh','work/e14/run-suites.sh']:
 c=subprocess.run([str(sh),'-n',str(O/'proposed'/name)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT);checks.append({'file':name,'parser':'sh -n only','exit':c.returncode,'executed_script':False});assert c.returncode==0,c.stdout
python=[p for p in (O/'proposed').rglob('*.py')]
for p in python:ast.parse(p.read_text(encoding='utf-8-sig'),filename=p.name)
ps=json.loads((O/'powershell-syntax.json').read_text(encoding='utf-8-sig'));assert all(x['passed'] for x in ps)
summary={'base':'a55dd3f59114adab7bce6e92b7b5fc5f2add43f7','proposed_files':18,'git_patch_files':17,'local_sha_patch_files':1,'python_ast_files':len(python),'powershell_ast_files':len(ps),'shell_syntax_files':2,'checks':checks,'runtime_execution':False,'main_untouched':True}
(O/'validation.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps({k:v for k,v in summary.items() if k!='checks'},ensure_ascii=False))
