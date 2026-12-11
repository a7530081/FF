from pathlib import Path
import json,subprocess,hashlib
R=Path(__file__).resolve().parents[3];O=Path(__file__).resolve().parent
git=['git','-c','safe.directory='+R.as_posix(),'-c','core.autocrlf=false','-C',str(R),'--literal-pathspecs']
def run(args,**kw):return subprocess.run(git+args,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,**kw)
def staged():return {x for x in run(['diff','--cached','--name-only','-z']).stdout.decode().split('\0') if x}
v=json.loads((O/'versions.json').read_text(encoding='utf-8'));assert run(['rev-parse','HEAD']).stdout.decode().strip()==v['base']
check=json.loads((O/'staged-validation.json').read_text(encoding='utf-8'));assert check['passed'] and check['new_match_count']==0
blobs=json.loads((O/'staged-blobs.json').read_text(encoding='utf-8'));by={x['path']:x for x in blobs};assert staged()==set(by)
current={}
for line in run(['ls-files','--stage','-z']).stdout.decode().split('\0'):
 if line:
  info,p=line.split('\t',1)
  if p in by:current[p]=info.split()[1]
assert all(current[p]==x['blob'] for p,x in by.items()),'Index changed after scan'
assert (R/'.gitignore').read_bytes()==(O/'gitignore-proposed.local.txt').read_bytes()
run(['restore','--staged','--pathspec-from-file='+str(O/'scope-paths.local.nul'),'--pathspec-file-nul']);assert not staged()
parts=[('config',lambda p:p.startswith('config/')),('data-nonstory',lambda p:p.startswith('data/') and not p.startswith('data/story/')),('data-story',lambda p:p.startswith('data/story/'))]
receipts=[]
for label,predicate in parts:
 selected=sorted(p for p in by if predicate(p));index=[f"100644 {by[p]['blob']}\t{p}\0" for p in selected];control=[]
 if label=='config':
  oid=run(['hash-object','-w','--stdin'],input=(O/'gitignore-proposed.local.txt').read_bytes()).stdout.decode().strip();index.append(f'100644 {oid}\t.gitignore\0');control=['.gitignore']
 run(['update-index','-z','--index-info'],input=''.join(index).encode('utf-8'));assert staged()==set(selected+control)
 # Use previously scanned immutable objects, not a fresh read of possibly changing source files.
 run(['commit','-m','codex: 上傳 config 與主線資料（任務 15） — '+label])
 commit=run(['rev-parse','HEAD']).stdout.decode().strip();changed={x for x in run(['diff-tree','--no-commit-id','--name-only','-r',commit,'-z']).stdout.decode().split('\0') if x};assert changed==set(selected+control)
 receipt={'part':label,'commit':commit,'data_files':len(selected),'data_bytes':sum(by[p]['bytes'] for p in selected),'control_files':control,'total_committed_files':len(changed),'verified_blob_reuse':True};receipts.append(receipt)
 (O/'commits.json').write_text(json.dumps(receipts,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(receipt),flush=True)
 assert not staged()
assert sum(x['data_files'] for x in receipts)==len(by)
print(json.dumps({'three_data_commits_complete':True,'files':len(by),'bytes':sum(x['bytes'] for x in by.values()),'state_committed':False}),flush=True)
