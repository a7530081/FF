from pathlib import Path
import json,os,stat,subprocess,hashlib,difflib
R=Path(__file__).resolve().parents[3];O=Path(__file__).resolve().parent
scope=json.loads((O/'scope.json').read_text(encoding='utf-8'));assessment=json.loads((O/'c-assessment.json').read_text(encoding='utf-8'))
include_c=assessment['summary']['all_allowed_numbering'];rows=scope['A']+scope['B']+(scope['C'] if include_c else []);expected={x['path'] for x in rows}
original=(R/'.gitignore').read_bytes();(O/'gitignore-original.local.txt').write_bytes(original)
families={}
for x in rows:
 p=Path(x['path']);parts=p.parts
 if parts[0]=='config':family='config';recursive=True
 elif len(parts)>=4:family='/'.join(parts[:3]);recursive=True
 else:family=p.parent.as_posix();recursive=False
 families.setdefault((family,recursive),set()).add(p.suffix)
lines=['','# Task15 approved data families; retain binary/archive/credential exclusions','!/config/','/config/**','!/data/','/data/**']
dirs=set()
for (family,recursive),exts in families.items():
 parts=family.split('/')
 for i in range(2,len(parts)+1):dirs.add('/'.join(parts[:i]))
for d in sorted(dirs,key=lambda x:(x.count('/'),x)):lines.append('!/'+d+'/')
for (family,recursive),exts in sorted(families.items()):
 if recursive:lines.append('!/'+family+'/**/')
 for ext in sorted(exts):lines.append('!/'+family+('/**/*' if recursive else '/*')+ext)
# Restore the original global protective suffix/directory rules after family negations.
for line in original.decode('utf-8-sig').splitlines():
 if line.startswith('*.') or (line.startswith('**/') and line!='**/data/') or line in {'.env','.env.*'}:
  if line not in lines:lines.append(line)
lines += ['/state/','/data/original-client/catalogue/README.md','/data/story/cutscenes/','/data/story/quests/','/data/story/jobquests/','/data/story/opening/','/data/story/*.*','/data/ui/','/data/reference/']
new=original.decode('utf-8')+'\n'+'\n'.join(lines)+'\n';(O/'gitignore-proposed.local.txt').write_bytes(new.encode('utf-8'))
fixture=O/'ignore-check-fixture';fixture.mkdir(exist_ok=True);(fixture/'.gitignore').write_bytes(new.encode('utf-8'))
allpaths=[]
for top in ['config','data']:
 for root,ds,fs in os.walk(R/top):
  ds[:]=[d for d in ds if not (getattr((Path(root)/d).lstat(),'st_file_attributes',0)&0x400)]
  for name in fs:allpaths.append((Path(root)/name).relative_to(R).as_posix())
probes={'config/new-rule.json':False,'data/jobs/generated/new-job/actions.json':False,'data/story/scenes/new-scene.json':False,'data/story/cutscenes/new.json':True,'data/story/quests/new.json':True,'data/story/jobquests/new.json':True,'data/story/opening/new.json':True,'data/story/new.json':True,'data/ui/new.json':True,'data/reference/new.json':True,'state/new.json':True,'data/jobs/generated/bin/x.json':True,'config/.env.json':True,'config/password.key':True,'config/a.zip':True,'data/original-client/catalogue/README.md':True}
inputs=allpaths+list(probes)
cmd=['git','-c','safe.directory='+R.as_posix(),'--git-dir='+str(R/'.git'),'--work-tree='+str(fixture),'check-ignore','--no-index','-z','--stdin']
p=subprocess.run(cmd,cwd=fixture,input=('\0'.join(inputs)+'\0').encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE);assert p.returncode in {0,1}
ignored=set(p.stdout.decode('utf-8').split('\0'));ignored.discard('');actual=set(allpaths)-ignored
check={'expected_files':len(expected),'unignored_existing_files':len(actual),'exact_scope_unignored':actual==expected,'unexpected_unignored':sorted(actual-expected),'approved_but_ignored':sorted(expected-actual),'probe_mismatches':[x for x,want in probes.items() if (x in ignored)!=want],'include_c':include_c,'rule_lines':len(lines),'original_sha256':hashlib.sha256(original).hexdigest()}
check['passed']=check['exact_scope_unignored'] and not check['probe_mismatches']
(O/'ignore-validation.json').write_text(json.dumps(check,ensure_ascii=False,indent=2),encoding='utf-8')
patch=''.join(x if x.endswith('\n') else x+'\n'+chr(92)+' No newline at end of file\n' for x in difflib.unified_diff(original.decode().splitlines(keepends=True),new.splitlines(keepends=True),fromfile='a/.gitignore',tofile='b/.gitignore'));(O/'gitignore.patch').write_bytes(patch.encode())
(O/'scope-paths.local.nul').write_bytes(('\0'.join(sorted(expected))+'\0').encode('utf-8'))
print(json.dumps(check,ensure_ascii=False))
if not check['passed']:raise SystemExit(2)
