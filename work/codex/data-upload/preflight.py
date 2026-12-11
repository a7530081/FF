from pathlib import Path
import json,os,stat,subprocess
R=Path(__file__).resolve().parents[3];O=Path(__file__).resolve().parent;I=R/'work/codex/data-inventory'
a=set(json.loads((I/'recommendations.json').read_text(encoding='utf-8'))['upload_exact_paths'])
def files(folder,recursive=False):
 p=R/folder;out=set();stack=[p]
 while stack:
  q=stack.pop()
  for e in os.scandir(q):
   s=e.stat(follow_symlinks=False)
   if getattr(s,'st_file_attributes',0)&0x400 or stat.S_ISLNK(s.st_mode):raise RuntimeError('Reparse point in approved scope: '+str(Path(e.path).relative_to(R)))
   if stat.S_ISDIR(s.st_mode):
    if recursive:stack.append(Path(e.path))
   elif stat.S_ISREG(s.st_mode):out.add(Path(e.path).relative_to(R).as_posix())
 return out
b=set()
for folder in ['config/dungeons','config/towns','data/original-client','data/original-client/items','data/original-client/mounts','data/original-client/corrections','data/original-client/opening','data/jobs','data/jobs/reference']:
 b|=files(folder,recursive=(folder=='data/jobs/reference'))-a
b.add('config/project.json')
c=files('data/story/scenes',True)-a
expected={'A':(8285,583161036),'B':(77,25665183),'C':(103,80578352)}
result={}; manifests={};errors=[]
for name,paths in [('A',a),('B',b),('C',c)]:
 rows=[]
 for p in sorted(paths):
  try:
   s=os.lstat(R/p)
   if getattr(s,'st_file_attributes',0)&0x400 or not stat.S_ISREG(s.st_mode):errors.append({'path':p,'kind':'not-regular-or-link'});continue
   rows.append({'path':p,'bytes':s.st_size,'mtime_ns':s.st_mtime_ns})
  except OSError as ex:errors.append({'path':p,'kind':type(ex).__name__})
 total=sum(x['bytes'] for x in rows);result[name]={'files':len(rows),'bytes':total,'expected_files':expected[name][0],'expected_bytes':expected[name][1],'match':(len(rows),total)==expected[name]};manifests[name]=rows
bad=[p for p in a|b|c if p.startswith(('state/','data/story/cutscenes/','data/story/quests/','data/story/jobquests/','data/story/opening/','data/ui/','data/reference/')) or p=='data/original-client/catalogue/README.md']
result['errors']=errors;result['forbidden_paths']=bad;result['disjoint']=not (a&b or a&c or b&c);result['passed']=all(result[k]['match'] for k in expected) and not errors and not bad and result['disjoint']
(O/'preflight.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');(O/'scope.json').write_text(json.dumps(manifests,ensure_ascii=False,indent=2),encoding='utf-8')
versions={k:subprocess.check_output(['git','-c','safe.directory='+R.as_posix(),'-C',str(R),'rev-parse',ref]).decode().strip() for k,ref in [('handbook','FETCH_HEAD'),('base','HEAD')]};(O/'versions.json').write_text(json.dumps(versions,indent=2),encoding='utf-8')
print(json.dumps(result))
if not result['passed']:raise SystemExit(2)
