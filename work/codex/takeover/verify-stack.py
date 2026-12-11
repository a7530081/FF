from pathlib import Path,PurePosixPath
import os,subprocess,json,hashlib,sys,uuid
O=Path(__file__).resolve().parent;R=O.parents[2];W=O/'wt';limit=int(sys.argv[1]) if len(sys.argv)>1 else 4;V=O/('tmp/verify-stack-'+str(limit)+'-'+uuid.uuid4().hex[:8]);V.mkdir(parents=True,exist_ok=True)
base='2311627';patches=sorted((O/'patches').glob('*.patch'))[:limit];assert len(patches)==limit
paths=set()
for p in patches:
 for line in p.read_text(encoding='utf-8').splitlines():
  if line.startswith(('--- a/','+++ b/')):
   f=line[6:];q=PurePosixPath(f);assert not q.is_absolute() and '..' not in q.parts and q.parts[0] in ['src','tests','tools','data','work','docs'];paths.add(f)
for f in sorted(paths):
 p=subprocess.run(['git','-c','safe.directory='+R.as_posix(),'-C',str(R),'show',base+':'+f],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 if p.returncode==0:
  dst=V/f;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(p.stdout)
 else:assert b'does not exist' in p.stderr or b'exists on disk, but not in' in p.stderr,p.stderr
prefix=V.relative_to(R).as_posix();steps=[]
for p in patches:
 for mode in ['check','apply']:
  cmd=['git','-c','safe.directory='+R.as_posix(),'-C',str(R),'apply','--directory='+prefix]
  if mode=='check':cmd.append('--check')
  cmd.append(str(p));r=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
  steps.append({'patch':p.name,'mode':mode,'exit':r.returncode,'detail':r.stdout.decode('utf-8',errors='replace')});assert r.returncode==0,steps[-1]
e=[]
expected=json.loads((O/'out'/('snapshot-'+str(limit).zfill(2)+'.local.json')).read_text(encoding='utf-8'))
for f in sorted(paths):
 a=(V/f).read_text(encoding='utf-8');b=expected[f];assert a==b,f
 if limit==4:assert (W/f).read_text(encoding='utf-8')==b,f
 e.append({'path':f,'sha256_lf':hashlib.sha256(a.encode()).hexdigest()})
(O/('verified-stack.json' if limit==4 else 'verified-stack-'+str(limit)+'.json')).write_text(json.dumps({'base':base,'steps':steps,'files':e,'all_equal_to_stage_snapshot':True,'final_stage_equal_to_tested_worktree':limit==4},ensure_ascii=False,indent=2),encoding='utf-8');print('clean apply verified',len(e),'files')
