from pathlib import Path
import json,os,ast,subprocess,hashlib
R=Path(__file__).resolve().parents[3];O=Path(__file__).resolve().parent
j=json.loads((O/'classification.json').read_text(encoding='utf-8'));files=json.loads((O/'state-metadata.local.json').read_text(encoding='utf-8'));g=json.loads((O/'generation-check.json').read_text(encoding='utf-8'));script=json.loads((O/'script-validation.json').read_text(encoding='utf-8-sig'))
assert script['PowerShellParseErrors']==0 and script['TargetSetMatches'] and not script['ScriptExecuted'] and not script['PreviewExecuted'];assert g['disjoint_from_all_keep_and_decision']
changed=[];missing=[]
for f in files:
 assert not f['path'].startswith(('state/original-client/','state/server-v31/'))
 try:s=(R/f['path']).lstat()
 except OSError:missing.append(f['path']);continue
 if s.st_size!=f['bytes'] or s.st_mtime_ns!=f['mtime_ns']:changed.append(f['path'])
base=['git','-c','safe.directory='+R.as_posix(),'-c','core.autocrlf=false','-C',str(R)]
source_changed=subprocess.check_output(base+['diff','--name-only','--','config','data','.gitignore']).decode().splitlines();assert not source_changed,'config/data/ignore changed after task15'
assert not subprocess.check_output(base+['diff','--cached','--name-only']).strip(),'Unexpected staged work'
assert not changed and not missing,'State metadata changed during audit; refresh required'
# Read-only inputs and expected tool existence, no imports or execution of project programs.
selected=[p for p in O.iterdir() if p.is_file() and '.local.' not in p.name and not p.name.startswith('refine')]
for p in selected:
 s=p.read_text(encoding='utf-8-sig')
 if p.suffix=='.py':ast.parse(s)
 name=os.environ.get('USERNAME','');assert not name or name.lower() not in s.lower(),p.name
 assert p.stat().st_size<20*1024*1024,p.name
 if p.suffix!='.ps1':p.write_bytes(('\n'.join(x.rstrip() for x in s.splitlines()).rstrip()+'\n').encode('utf-8'))
validation={'classification_file_total':sum(x['files'] for x in j['summary'].values()),'metadata_file_total':len(files),'partition_counts_and_bytes_match':sum(x['files'] for x in j['summary'].values())==len(files) and sum(x['bytes'] for x in j['summary'].values())==sum(x['bytes'] for x in files),'state_metadata_changed':len(changed),'state_files_missing':len(missing),'config_data_ignore_unchanged_since_task15':True,'no_protected_directory_entered':True,'no_state_content_opened':True,'candidate_paths':g['targets'],'candidate_bytes':g['target_bytes'],'script_parsed_only':True,'script_executed':False,'script_preview_executed':False,'artifact_username_check_pass':True,'delete_move_rename_operations_executed':0}
(O/'validation.json').write_text(json.dumps(validation,indent=2),encoding='utf-8');selected.append(O/'validation.json')
(O/'commit-files.local.json').write_text(json.dumps(sorted(set(p.relative_to(R).as_posix() for p in selected)),indent=2),encoding='utf-8')
print(json.dumps(validation))
