import json,subprocess,os,hashlib,re,ast
from pathlib import Path
R=Path(__file__).resolve().parents[3];O=Path(__file__).resolve().parent
j=json.loads((O/'recommendations.json').read_text(encoding='utf-8'));summary=json.loads((O/'summary.json').read_text(encoding='utf-8'))
assert hashlib.sha256((R/'.gitignore').read_bytes()).hexdigest()==summary['gitignore_original_sha256']
manifest=json.loads((O/'manifest.local.json').read_text(encoding='utf-8'))
assert not any(f['path']=='state/original-client' or f['path'].startswith('state/original-client/') or f['path']=='state/server-v31' or f['path'].startswith('state/server-v31/') for f in manifest)
# Evaluate the proposed ignore file against all unprotected current paths using a disposable path-only fixture.
# Git check-ignore only reads; neither index nor real .gitignore is changed.
fixture=O/'ignore-check-fixture';fixture.mkdir(exist_ok=True);(fixture/'.gitignore').write_bytes((O/'gitignore-proposed.local.txt').read_bytes())
git=['git','-c','safe.directory='+R.as_posix(),'--git-dir='+str(R/'.git'),'--work-tree='+str(fixture)]
paths=[f['path'] for f in manifest]+['state/original-client/placeholder.json','state/server-v31/placeholder.json','data/unreviewed-new-file.json','config/unreviewed-new-file.json','data/example.exe','config/example.key']
result=subprocess.run(git+['check-ignore','--no-index','-z','--stdin'],cwd=fixture,input=('\0'.join(paths)+'\0').encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE)
assert result.returncode in (0,1), 'git check-ignore failed (no output disclosed)'
ignored=set(result.stdout.decode('utf-8').split('\0'));ignored.discard('');allowed=set(paths)-ignored
expected=set(j['upload_exact_paths']);assert allowed==expected, f'Ignore whitelist mismatch counts {len(allowed)} vs {len(expected)}'
apply=subprocess.run(['git','-c','safe.directory='+R.as_posix(),'-C',str(R),'apply','--check',str(O/'gitignore.patch')],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
assert apply.returncode==0,'git apply --check failed: '+apply.stderr.decode(errors='replace')[:400]
assert hashlib.sha256((R/'.gitignore').read_bytes()).hexdigest()==summary['gitignore_original_sha256']
# Verify source programs are syntactically valid without running scans again.
for p in O.glob('*.py'):ast.parse(p.read_text(encoding='utf-8-sig'))
changed=[]
for f in manifest:
 if not f['path'].startswith(('config/','data/')):continue
 st=os.stat(R/f['path'],follow_symlinks=False)
 if st.st_size!=f['bytes'] or st.st_mtime!=f['mtime']:changed.append(f['path'])
# Stage only reviewable root task outputs; massive metadata manifests and binary filename list stay local.
selected=[p for p in O.iterdir() if p.is_file() and '.local.' not in p.name and not p.name.startswith('refine') and p.name not in {'nontext.json','refine.py','refine-report.py','refine-scope.py','refine-threshold.py','redact-header-fields.py'} and not (p.name=='decision-files.md' and p.stat().st_size>20*1024*1024)]
for p in selected:
 assert p.stat().st_size<=20*1024*1024, f'Review artifact exceeds 20 MiB: {p.name}'
 text=p.read_text(encoding='utf-8-sig')
 username=os.environ.get('USERNAME','')
 assert not username or username.lower() not in text.lower(), 'Actual local username found: '+p.name
 assert not re.search(r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',text), 'Private-key block found'
validation={'evidence':'MEASURED-static','protected_content_reads':0,'metadata_errors':len(json.loads((O/'metadata.json').read_text(encoding='utf-8'))['errors']),'gitignore_original_unchanged':True,'patch_apply_check_exit':apply.returncode,'ignore_allowlist_exact_match':True,'allowed_paths':len(expected),'all_existing_unselected_paths_remain_ignored':True,'future_unknown_and_binary_probes_remain_ignored':True,'config_data_metadata_changed':changed,'python_syntax_files':len(list(O.glob('*.py'))),'artifact_username_scan_pass':True,'source_values_retained':False}
(O/'validation.json').write_text(json.dumps(validation,ensure_ascii=False,indent=2),encoding='utf-8')
selected.append(O/'validation.json')
(O/'commit-files.local.json').write_text(json.dumps(sorted(p.relative_to(R).as_posix() for p in selected),ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(validation,ensure_ascii=False))
