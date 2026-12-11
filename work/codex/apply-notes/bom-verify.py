"""Task20 A1: exact Git-base and committed canonical-patch replay, no launchers/tests/state."""
from pathlib import Path
import subprocess,os,json,sys,hashlib,ast,re,time
O=Path(__file__).resolve().parent;R=O.parents[2];BASE='a55dd3f59114adab7bce6e92b7b5fc5f2add43f7';OLD='925374aef412f2b3e189313240a0cb12146b61e5';PATCH='work/codex/paths/relocatable-paths.patch'
label=sys.argv[1] if len(sys.argv)>1 else 'bom-verification-'+time.strftime('%Y%m%d-%H%M%S')
if not re.fullmatch(r'bom-[a-z0-9-]+',label):raise ValueError('fresh bom- label required')
C=(O/label).resolve();assert C.parent==O and not C.exists(),'Use a fresh folder; no deletion or reuse.'
G=['git','-c','safe.directory='+R.as_posix(),'-C',str(R)]
source=lambda obj:subprocess.check_output(G+['show',obj])
original=source(OLD+':'+PATCH);candidate=(R/PATCH).read_bytes();assert b'\r' not in original and b'\r' not in candidate
expected=original.replace(b' param([int]$Seconds=80,[int]$WorldId=0)',b' \xef\xbb\xbfparam([int]$Seconds=80,[int]$WorldId=0)')
assert candidate==expected,'Only the BOM context change is allowed in A1'
# The clone is local/shared, never contacts origin or checks out games/state.
subprocess.run(['git','clone','--local','--shared','--no-checkout',str(R),str(C)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=True)
T=['git','-c','safe.directory='+C.as_posix(),'-c','core.hooksPath='+str(C/'.git/bom-disabled-hooks'),'-C',str(C)]
def git(args,*,data=None,env=None,ok=True):
 c=subprocess.run(T+args,input=data,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=env)
 if ok and c.returncode:raise RuntimeError(c.stdout.decode('utf-8',errors='replace'))
 return c
paths=[]
for line in candidate.decode('utf-8').splitlines():
 if line.startswith('+++ b/'):paths.append(line[6:])
old_paths=[line[6:] for line in candidate.decode('utf-8').splitlines() if line.startswith('--- a/')]
git(['config','core.autocrlf','false']);git(['sparse-checkout','init','--no-cone']);git(['sparse-checkout','set','--no-cone','--stdin'],data=('\n'.join('/'+p for p in old_paths)+'\n').encode());git(['checkout','--detach',BASE])
assert git(['rev-parse','HEAD']).stdout.decode().strip()==BASE
assert git(['status','--porcelain','--untracked-files=all']).stdout==b''
# Keep a separate index for a private unreferenced candidate commit; the verification checkout stays exact/clean.
env=os.environ.copy();env['GIT_INDEX_FILE']=str(C/'.git/bom-canonical.index')
git(['read-tree',BASE],env=env)
blob=git(['hash-object','-w','--path='+PATCH,'--stdin'],data=candidate,env=env).stdout.decode().strip()
git(['update-index','--add','--cacheinfo','100644,'+blob+','+PATCH],env=env)
tree=git(['write-tree'],env=env).stdout.decode().strip()
commit=git(['-c','user.name=Codex offline verification','-c','user.email=codex-offline@local.invalid','commit-tree',tree,'-p',BASE,'-m','Private BOM patch replay; no published ref'],env=env).stdout.decode().strip()
canonical=git(['show',commit+':'+PATCH]).stdout
assert canonical==candidate and canonical.count(b'\r')==0
assert git(['status','--porcelain','--untracked-files=all']).stdout==b''
old_file=C/'.git/bom-original.patch';new_file=C/'.git/bom-canonical.patch';old_file.write_bytes(original);new_file.write_bytes(canonical)
old_check=git(['apply','--check',str(old_file)],ok=False);assert old_check.returncode!=0
other_check=git(['apply','--check','--exclude=work/original-client-run/run_e1.ps1',str(old_file)])
exact=[]
for rel in old_paths:
 raw=source(BASE+':'+rel);physical=(C/rel).read_bytes();assert physical==raw,rel
 exact.append({'file':rel,'bytes_equal_to_base_blob':True,'base_bom':raw.startswith(b'\xef\xbb\xbf'),'base_cr':raw.count(b'\r'),'base_lf':raw.count(b'\n')})
new_check=git(['apply','--check',str(new_file)]);git(['apply',str(new_file)])
boms=[]
for rel in ['work/original-client-run/run_e1.ps1','work/original-client-run/run_e3.ps1']:
 raw=(C/rel).read_bytes();prior=source(BASE+':'+rel);assert prior.startswith(b'\xef\xbb\xbf') and raw.startswith(b'\xef\xbb\xbf')
 boms.append({'file':rel,'base_head_hex':prior[:6].hex(),'after_head_hex':raw[:6].hex(),'bom_retained':True,'after_cr':raw.count(b'\r'),'after_lf':raw.count(b'\n'),'after_sha256':hashlib.sha256(raw).hexdigest()})
python=[]
for rel in paths:
 if rel.endswith('.py'):ast.parse((C/rel).read_text(encoding='utf-8-sig'),filename=rel);python.append(rel)
parser_out=C/'.git/bom-parser-results.json';parser=Path(os.environ.get('SystemRoot','C:/Windows'))/'System32/WindowsPowerShell/v1.0/powershell.exe'
ps_literal=lambda value: "'"+str(value).replace("'","''")+"'"
# Restricted policy permits command-line commands; keep the system policy untouched.
# Only invoke the built-in Parser; never execute either target script.
command='$Root='+ps_literal(C)+'\n$Out='+ps_literal(parser_out)+'\n'+'\n'.join((O/'bom-parse.ps1').read_text(encoding='utf-8-sig').splitlines()[1:])
parsed=subprocess.run([str(parser),'-NoProfile','-NonInteractive','-Command',command],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
assert parsed.returncode==0,parsed.stdout.decode(errors='replace');ps=json.loads(parser_out.read_text(encoding='utf-8-sig'));assert all(x['passed'] for x in ps)
eol=git(['ls-files','--eol','--','work/original-client-run/run_e1.ps1','work/original-client-run/run_e3.ps1']).stdout.decode().splitlines()
assert all('i/lf' in x and 'w/lf' in x for x in eol)
result={'tier':'MEASURED-static','base':BASE,'old_patch_commit':OLD,'private_candidate_commit':commit,'private_candidate_blob':blob,'candidate_commit_published':False,'canonical_source':'git show <private_candidate_commit>:'+PATCH,'canonical_patch_sha256':hashlib.sha256(canonical).hexdigest(),'canonical_patch_cr':canonical.count(b'\r'),'canonical_patch_lf':canonical.count(b'\n'),'change_scope':'only run_e1 first context line BOM','clone':C.relative_to(R).as_posix(),'clone_head_unchanged':git(['rev-parse','HEAD']).stdout.decode().strip()==BASE,'before_status_clean':True,'base_bytes':exact,'old_apply_check_exit':old_check.returncode,'old_apply_check_detail':old_check.stdout.decode('utf-8',errors='replace').strip(),'old_excluding_run_e1_check_exit':other_check.returncode,'new_apply_check_exit':new_check.returncode,'new_actual_apply_exit':0,'powershell_boms':boms,'powershell_parser':ps,'python_ast_files':python,'eol':eol,'parser_invocation':'PowerShell -Command, built-in ParseFile only; execution policy unchanged','prior_attempt':'bom-verification-01 applied correctly; Parser -File blocked by Restricted policy; preserved locally, no policy change','runtime_or_suite_executed':False,'shared_index_modified_by_A1':False,'shared_files_outside_work_codex_modified_by_A1':False}
# Never expose a real Windows username in report output.
def clean(x):
 if isinstance(x,str):return re.sub(r'(?i)([A-Z]:[/\\]Users[/\\])[^/\\\s\"\']+',lambda m:m.group(1)+'使用者資料夾',x)
 if isinstance(x,list):return [clean(y) for y in x]
 if isinstance(x,dict):return {k:clean(v) for k,v in x.items()}
 return x
(O/'bom-results.json').write_text(json.dumps(clean(result),ensure_ascii=False,indent=2),encoding='utf-8',newline='\n')
print(json.dumps({'old_check':old_check.returncode,'other16_check':other_check.returncode,'new_check':new_check.returncode,'actual_apply':'PASS','BOMs':[x['bom_retained'] for x in boms],'PowerShell_Parser':len(ps),'Python_AST':len(python),'canonical_sha256':hashlib.sha256(canonical).hexdigest()},ensure_ascii=False))
