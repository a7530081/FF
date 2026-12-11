"""Task20 E: replay published patches on Claude's committed 5235e88 in fresh local clones."""
from pathlib import Path
import os,sys,subprocess,json,re,hashlib,time
O=Path(__file__).resolve().parent;R=O.parents[2];BASE='5235e88c02f0f0576cc5b366dd34287ec1b456c6';PUB='925374aef412f2b3e189313240a0cb12146b61e5';BOM='21fc5e620a18295d518726db68152ff9cb437f5e'
COMMON='work/quest-data/common.py';EXPECTED_COMMON='93bffda5d788d70146d7cf6a2f1e2f141a19f11b8be5f35803b6ca6da52f343e'
SPECS=[('fifo-gauge',PUB,'work/codex/pack11/fifo-gauge.patch'),('counter-policy',PUB,'work/codex/kill-binding/counter-policy.patch'),('relocatable-paths',BOM,'work/codex/paths/relocatable-paths.patch'),('local-quest-data',BOM,'work/codex/paths/local-quest-data.patch')]
ENV=os.environ.copy();ENV.update(GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='NUL',GIT_TERMINAL_PROMPT='0',GIT_LFS_SKIP_SMUDGE='1')

def git(repo,*args,ok=True):
 p=subprocess.run(['git','-c','safe.directory='+Path(repo).as_posix(),'-c','core.hooksPath='+str(O/'rebase-disabled-hooks'),'-c','core.fsmonitor=false','-C',str(repo),*map(str,args)],env=ENV,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
 if ok and p.returncode:raise RuntimeError('git '+str(args)+'\n'+p.stdout.decode('utf-8',errors='replace')[-2500:])
 return p

def eol(raw):
 n=raw.count(b'\r\n');return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'logical_lf_sha256':hashlib.sha256(raw.replace(b'\r\n',b'\n')).hexdigest(),'crlf':n,'bare_lf':raw.count(b'\n')-n,'bare_cr':raw.count(b'\r')-n,'utf8_bom':raw.startswith(b'\xef\xbb\xbf')}

def stats(repo,paths):return {'files':{x:eol((repo/x).read_bytes()) for x in paths if (repo/x).exists()},'ls_files_eol':git(repo,'ls-files','--eol','--',*paths).stdout.decode('utf-8').splitlines()}

def canonical():
 result=[]
 for name,commit,path in SPECS:
  raw=git(R,'show',commit+':'+path).stdout;assert b'\r' not in raw,path
  old=[l[6:] for l in raw.decode('utf-8').splitlines() if l.startswith('--- a/')];targets=[l[6:] for l in raw.decode('utf-8').splitlines() if l.startswith('+++ b/')]
  result.append({'name':name,'publication_commit':commit,'patch':path,'raw':raw,'sha256':hashlib.sha256(raw).hexdigest(),'old_paths':old,'targets':targets})
 return result

def run(label,autocrlf,patches):
 dest=(O/(label+('-true' if autocrlf else '-false'))).resolve();assert dest.parent==O and not dest.exists(),'fresh rebase- clone required'
 all_old=sorted({p for item in patches for p in item['old_paths'] if p!=COMMON})
 clone=subprocess.run(['git','-c','init.templateDir=','-c','core.hooksPath='+str(O/'rebase-disabled-hooks'),'clone','--local','--shared','--no-checkout','--no-tags','--no-recurse-submodules',str(R),str(dest)],env=ENV,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);assert clone.returncode==0,clone.stdout.decode(errors='replace')
 git(dest,'config','core.autocrlf',str(autocrlf).lower());git(dest,'config','core.safecrlf','false');git(dest,'sparse-checkout','init','--no-cone');git(dest,'sparse-checkout','set','--no-cone','--',*['/'+p for p in all_old]);git(dest,'checkout','--detach',BASE)
 assert git(dest,'rev-parse','HEAD').stdout.decode().strip()==BASE
 assert git(dest,'status','--porcelain','--untracked-files=all').stdout==b''
 # Confirm missing common.py is really outside the new Git base; never claim it is reproducible from main.
 assert git(dest,'cat-file','-e',BASE+':'+COMMON,ok=False).returncode!=0
 rows=[]
 for item in patches:
  exception=None
  if item['name']=='local-quest-data':
   raw=(R/COMMON).read_bytes();assert raw==(R/COMMON).read_bytes(),'concurrent local common edit'
   actual=hashlib.sha256(raw).hexdigest();assert actual==EXPECTED_COMMON,'local common SHA mismatch: '+actual
   p=dest/COMMON;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
   exception={'kind':'untracked local own source, not Git baseline','source':COMMON,'expected_sha256':EXPECTED_COMMON,'actual_sha256':actual,'copied_only_to_codex_clone':True}
  f=dest/'.git'/('rebase-'+item['name']+'.patch');f.write_bytes(item['raw'])
  before=stats(dest,item['targets']);plain=git(dest,'apply','--check',f,ok=False);ignored=None;args=[]
  if plain.returncode:
   ignored=git(dest,'apply','--check','--ignore-whitespace',f,ok=False)
   if ignored.returncode:
    failure={'base':BASE,'patch':item['patch'],'plain_exit':plain.returncode,'plain_detail':plain.stdout.decode('utf-8',errors='replace'),'ignore_exit':ignored.returncode,'ignore_detail':ignored.stdout.decode('utf-8',errors='replace')};(O/'rebase-conflict.json').write_text(json.dumps(failure,ensure_ascii=False,indent=2),encoding='utf-8');raise RuntimeError('semantic conflict; inspect rebase-conflict.json')
   args=['--ignore-whitespace']
  git(dest,'apply',*args,f);applied=stats(dest,item['targets'])
  restore=[p for p,s in before['files'].items() if s['crlf']>0 and s['bare_lf']==0 and s['bare_cr']==0]
  for rel in restore:
   p=dest/rel;raw=p.read_bytes();lf=raw.replace(b'\r\n',b'\n');assert b'\r' not in lf,rel;p.write_bytes(lf.replace(b'\n',b'\r\n'))
  normalized=stats(dest,item['targets'])
  for rel,s in applied['files'].items():
   n=normalized['files'][rel];assert n['logical_lf_sha256']==s['logical_lf_sha256'] and n['utf8_bom']==s['utf8_bom'],rel
  for rel in restore:
   s=normalized['files'][rel];assert s['bare_lf']==0 and s['bare_cr']==0,rel
  if item['name']=='relocatable-paths':
   for rel in ['work/original-client-run/run_e1.ps1','work/original-client-run/run_e3.ps1']:assert normalized['files'][rel]['utf8_bom']
  row={k:v for k,v in item.items() if k not in ['raw','old_paths','targets']};row.update(new_base=BASE,plain_apply_check_exit=plain.returncode,ignore_whitespace_check_exit=None if ignored is None else ignored.returncode,plain_check_tail=plain.stdout.decode('utf-8',errors='replace').splitlines()[-5:],applied_args=args,actual_apply_exit=0,restore_to_crlf=restore,before=before,after_apply_before_normalization=applied,after_normalization=normalized,local_source_exception=exception,status='PASS')
  rows.append(row);print('autocrlf',autocrlf,item['name'],'plain',plain.returncode,'ignore',None if ignored is None else ignored.returncode,'restore',len(restore),flush=True)
 output={'tier':'MEASURED-static Git apply and EOL only','base':BASE,'clone':dest.relative_to(R).as_posix(),'config':{'core.autocrlf':autocrlf,'global_and_system_config':'disabled','hooks_and_fsmonitor':'disabled'},'initial_status':'clean tracked/untracked files','head_unchanged':git(dest,'rev-parse','HEAD').stdout.decode().strip()==BASE,'patches':rows,'rebased_patch_needed':False,'tests_or_build_or_listeners_or_windows':False,'shared_index_modified':False,'shared_source_outside_work_codex_modified':False}
 (O/('rebase-'+str(autocrlf).lower()+'-results.json')).write_text(json.dumps(output,ensure_ascii=False,indent=2),encoding='utf-8',newline='\n');return output
if __name__=='__main__':
 label=sys.argv[1] if len(sys.argv)>1 else 'rebase-'+time.strftime('%Y%m%d-%H%M%S');assert re.fullmatch(r'rebase-[a-z0-9-]+',label)
 patches=canonical();results=[]
 for flag in [False,True]:results.append(run(label,flag,patches))
 (O/'rebase-results.json').write_text(json.dumps({'base':BASE,'runs':results},ensure_ascii=False,indent=2),encoding='utf-8',newline='\n');print('E complete',len(results)*len(patches),'actual applications')
