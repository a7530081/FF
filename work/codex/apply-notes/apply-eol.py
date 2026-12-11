from pathlib import Path
import os,subprocess,json,hashlib,time
O=Path(__file__).resolve().parent;R=O.parents[2];INV=json.loads((O/'eol-inventory.json').read_text(encoding='utf-8'));PUB=INV['publication_commit'];PATCHES={p['patch']:p for p in INV['patches']}
# No global/system git hooks, filters or credential interaction. All mutations are under clones/<new-label>.
ENV=os.environ.copy();ENV.update(GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='NUL',GIT_TERMINAL_PROMPT='0',GIT_LFS_SKIP_SMUDGE='1')
(O/'clones').mkdir(exist_ok=True)
def git(cwd,*args,ok=True):
 cmd=['git','-c','safe.directory='+Path(cwd).as_posix(),'-c','core.hooksPath='+str(O/'clones/no-hooks'),'-c','core.fsmonitor=false','-C',str(cwd),*map(str,args)];p=subprocess.run(cmd,env=ENV,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
 if ok and p.returncode:raise RuntimeError(' '.join(map(str,args))+'\n'+p.stdout.decode('utf-8',errors='replace')[-5000:])
 return p

def eol(b):return {'crlf':b.count(b'\r\n'),'bare_lf':b.count(b'\n')-b.count(b'\r\n'),'bare_cr':b.count(b'\r')-b.count(b'\r\n'),'utf8_bom':b.startswith(b'\xef\xbb\xbf'),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'lf_sha256':hashlib.sha256(b.replace(b'\r\n',b'\n')).hexdigest()}
def stat(repo,paths):
 raw=git(repo,'ls-files','--eol','--',*paths).stdout.decode('utf-8').splitlines();return {'ls_files_eol':raw,'files':{p:eol((repo/p).read_bytes()) for p in paths if (repo/p).exists()}}
def canonical(path):
 data=git(R,'show',PUB+':'+path).stdout;assert data.count(b'\r')==0,'canonical patch must be LF';out=O/'canonical'/path;out.parent.mkdir(parents=True,exist_ok=True)
 if out.exists():assert out.read_bytes()==data,'canonical fixture mismatch'
 else:out.write_bytes(data)
 return out

def checkout(label,base,paths,autocrlf):
 dest=(O/'clones'/label).resolve();assert dest.is_relative_to((O/'clones').resolve()) and not dest.exists(),'new clone directory required'
 p=subprocess.run(['git','-c','init.templateDir=','-c','core.hooksPath='+str(O/'clones/no-hooks'),'clone','--local','--shared','--no-checkout','--no-tags','--no-recurse-submodules',str(R),str(dest)],env=ENV,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);assert p.returncode==0,p.stdout.decode(errors='replace')
 git(dest,'config','core.autocrlf',str(autocrlf).lower());git(dest,'config','core.safecrlf','false');git(dest,'config','core.fsmonitor','false');git(dest,'sparse-checkout','init','--no-cone');git(dest,'sparse-checkout','set','--no-cone','--',*['/'+p for p in sorted(set(paths)|{'.gitignore'})]);git(dest,'checkout','--detach',base)
 clean=git(dest,'status','--porcelain','--untracked-files=no').stdout.decode();assert not clean,clean
 return dest

def apply_one(repo,path):
 item=PATCHES[path];patch=canonical(path);targets=[f['path'] for f in item['files']];before=stat(repo,targets);plain=git(repo,'apply','--check',patch,ok=False);ignored=None
 args=[]
 if plain.returncode:
  ignored=git(repo,'apply','--check','--ignore-whitespace',patch,ok=False)
  if ignored.returncode:raise RuntimeError(path+' failed both checks\n'+ignored.stdout.decode(errors='replace')[-5000:])
  args=['--ignore-whitespace']
 git(repo,'apply',*args,patch);applied=stat(repo,targets)
 # Restore files whose CURRENT pre-apply working bytes were CRLF. Preserve BOM and all non-newline bytes.
 restore=[p for p,s in before['files'].items() if s['crlf']>0 and s['bare_lf']==0 and s['bare_cr']==0]
 for p in restore:
  f=repo/p;b=f.read_bytes();lf=b.replace(b'\r\n',b'\n');assert b'\r' not in lf,p;new=lf.replace(b'\n',b'\r\n');assert (new.startswith(b'\xef\xbb\xbf'))==before['files'][p]['utf8_bom'],p;f.write_bytes(new)
 normalized=stat(repo,targets)
 for p in restore:assert normalized['files'][p]['bare_lf']==0 and normalized['files'][p]['bare_cr']==0,p
 # Re-normalization must be idempotent, with text content exactly matching post-apply logical lines.
 for p,s in applied['files'].items():assert normalized['files'][p]['lf_sha256']==s['lf_sha256'],p
 for p in restore:
  assert normalized['files'][p]['utf8_bom']==before['files'][p]['utf8_bom']
  b=(repo/p).read_bytes();assert b==b.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n'),p
 return {'patch':path,'publication_commit':PUB,'patch_sha256':hashlib.sha256(patch.read_bytes()).hexdigest(),'prerequisites':item['prerequisites'],'draft':item['draft'],'plain_apply_check_exit':plain.returncode,'plain_apply_check_tail':plain.stdout.decode('utf-8',errors='replace').splitlines()[-8:],'ignore_whitespace_check_exit':None if ignored is None else ignored.returncode,'applied_args':args,'restore_to_crlf':restore,'before':before,'after_apply_before_normalization':applied,'after_normalization':normalized,'status':'PASS'}

def run(label,paths,autocrlf):
 targets=sorted({f['path'] for p in paths for f in PATCHES[p]['files']});base=PATCHES[paths[0]]['base'];repo=checkout(label,base,targets,autocrlf);results=[]
 for p in paths:
  r=apply_one(repo,p);results.append(r);print(Path(p).name,'plain',r['plain_apply_check_exit'],'ignore',r['ignore_whitespace_check_exit'],'restore',len(r['restore_to_crlf']),flush=True)
  q=repo/'data/original-client/quests/playable.json'
  if q.exists():r['playable_count']=len(json.loads(q.read_text(encoding='utf-8'))['quests'])
 output={'tier':'MEASURED-static apply and EOL metadata only','label':label,'base':base,'clone_path_relative_to_task':'clones/'+label,'config':{'core.autocrlf':autocrlf,'core.safecrlf':False,'global_and_system_config':'disabled','network':'local clone only, no fetch','shared_objects':'read-only source object alternates'},'initial_status':'clean tracked files','patches':results,'final_status':git(repo,'status','--porcelain','--untracked-files=no').stdout.decode('utf-8').splitlines()};(O/(label+'-results.json')).write_text(json.dumps(output,ensure_ascii=False,indent=2),encoding='utf-8');return output
if __name__=='__main__':
 import argparse
 ap=argparse.ArgumentParser(description='Reproduce canonical LF patch application in a NEW local sparse clone; never changes main worktree.');ap.add_argument('case',choices=['counter','takeover02','takeover04']);ap.add_argument('--label',required=True);ap.add_argument('--autocrlf',choices=['true','false'],default='false');a=ap.parse_args()
 import re
 assert re.fullmatch(r'[a-zA-Z0-9_-]+',a.label),'label must be simple new folder name'
 if a.case=='counter':paths=['work/codex/kill-binding/counter-policy.patch']
 else:
  n=2 if a.case=='takeover02' else 4;paths=sorted(p for p in PATCHES if '/takeover/' in p and int(Path(p).name[:2])<=n)
 run(a.label,paths,a.autocrlf=='true')
