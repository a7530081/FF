from pathlib import Path
import json,subprocess,ast,re,hashlib,os,time
R=Path(__file__).resolve().parents[3];O=Path(__file__).resolve().parent;I=R/'work/codex/data-inventory'
git=['git','-c','safe.directory='+R.as_posix(),'-c','core.autocrlf=false','-C',str(R)]
def run(args,**kw):return subprocess.run(git+args,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,**kw)
assert run(['branch','--show-current']).stdout.strip()==b'main'
assert not run(['diff','--cached','--name-only','-z']).stdout, 'Existing staged work; nothing changed.'
scope=json.loads((O/'scope.json').read_text(encoding='utf-8'));allowed={f['path']:f for k in ['A','B','C'] for f in scope[k]};cpaths={x['path'] for x in scope['C']}
assert json.loads((O/'preflight.json').read_text(encoding='utf-8'))['passed']
assert json.loads((O/'ignore-validation.json').read_text(encoding='utf-8'))['passed']
assert json.loads((O/'c-assessment.json').read_text(encoding='utf-8'))['summary']['all_allowed_numbering']
original=(O/'gitignore-original.local.txt').read_bytes();assert (R/'.gitignore').read_bytes()==original
for p,f in allowed.items():
 s=(R/p).lstat();assert s.st_size==f['bytes'] and s.st_mtime_ns==f['mtime_ns'],'Source metadata changed: '+p
(R/'.gitignore').write_bytes((O/'gitignore-proposed.local.txt').read_bytes())
run(['--literal-pathspecs','add','--pathspec-from-file='+str(O/'scope-paths.local.nul'),'--pathspec-file-nul'])
staged=set(run(['diff','--cached','--name-only','-z']).stdout.decode().rstrip('\0').split('\0'));assert staged==set(allowed),'Index differs from approved union'
entries={}
for x in run(['ls-files','--stage','-z']).stdout.decode().split('\0'):
 if not x:continue
 info,p=x.split('\t',1)
 if p in staged:entries[p]=info.split()[1]
# Reuse task14 patterns without importing or running its scanner.
tree=ast.parse((I/'scan.py').read_text(encoding='utf-8-sig'));node=next(n.value for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='patterns' for t in n.targets));patterns={ast.literal_eval(k):re.compile(ast.literal_eval(v.args[0])) for k,v in zip(node.keys,node.values)}
baseline={x['path']:set(x['types']) for x in json.loads((I/'scan-findings.json').read_text(encoding='utf-8'))['findings']};proto=re.compile(r'function<(?P<id>\d+(?:\.\d+)+)>');ipv4=patterns['ipv4-shape']
findings=[];failures=[];proof=[];start=time.monotonic();cat=subprocess.Popen(git+['cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
for i,p in enumerate(sorted(staged),1):
 oid=entries[p];cat.stdin.write((oid+'\n').encode());cat.stdin.flush();head=cat.stdout.readline().decode().strip().split();size=int(head[-1]);raw=cat.stdout.read(size);assert len(raw)==size;assert cat.stdout.read(1)==b'\n'
 if size!=allowed[p]['bytes']:failures.append({'file':p,'kind':'staged size differs from source scope'})
 if size>100_000_000:failures.append({'file':p,'kind':'over100MB'})
 binary=b'\x00' in raw[:8192] or raw.startswith((b'PK\x03\x04',b'MZ',b'7z\xbc\xaf\x27\x1c',b'Rar!'))
 kinds=set()
 try:text=raw.decode('utf-8-sig')
 except UnicodeDecodeError:text='';binary=True
 if binary:failures.append({'file':p,'kind':'binary/archive/nonUTF8'})
 for offset in range(0,len(text),1024*1024):
  s=text[max(0,offset-2048):offset+1024*1024]
  for kind,pattern in patterns.items():
   if kind not in kinds and pattern.search(s):kinds.add(kind)
 old=baseline.get(p,set());new=kinds-old
 if new:failures.append({'file':p,'kind':'new-scan-match','types':sorted(new)})
 if kinds:
  findings.append({'file':p,'types':sorted(kinds)})
  if p not in cpaths or kinds-{'ipv4-shape'}:failures.append({'file':p,'kind':'non-approved scan match','types':sorted(kinds)})
  elif 'ipv4-shape' in kinds:
   obj=json.loads(text);stack=[obj];count=0;bad=0
   while stack:
    val=stack.pop()
    if isinstance(val,dict):stack.extend(val.values())
    elif isinstance(val,list):stack.extend(val)
    elif isinstance(val,str):
     spans=[m.span('id') for m in proto.finditer(val)]
     for m in ipv4.finditer(val):
      count+=1
      if not any(a<=m.start() and m.end()<=b for a,b in spans):bad+=1
   proof.append({'file':p,'matches':count,'not_prototype':bad,'kind':'Lua prototype numbering'})
   if bad:failures.append({'file':p,'kind':'IPv4 shape outside allowed prototype numbering'})
 proofhash={'path':p,'blob':oid,'bytes':size,'sha256':hashlib.sha256(raw).hexdigest()}
 if i==1:hashes=[]
 hashes.append(proofhash)
 if i%1000==0:print(json.dumps({'scanned_staged_files':i,'total':len(staged),'seconds':round(time.monotonic()-start,1)}),flush=True)
cat.stdin.close();assert cat.wait()==0
j={'passed':not failures,'staged_exact_union':True,'files':len(staged),'bytes':sum(x['bytes'] for x in hashes),'findings':findings,'failures':failures,'c_numeric_proof':proof,'new_match_count':sum(x['kind']=='new-scan-match' for x in failures),'no_state':not any(p.startswith('state/') for p in staged),'no_binary_or_archive':not any(x['kind']=='binary/archive/nonUTF8' for x in failures),'seconds':round(time.monotonic()-start,2)}
(O/'staged-validation.json').write_text(json.dumps(j,ensure_ascii=False,indent=2),encoding='utf-8');(O/'staged-blobs.json').write_text(json.dumps(hashes,indent=2),encoding='utf-8')
if failures:
 run(['restore','--staged','--pathspec-from-file='+str(O/'scope-paths.local.nul'),'--pathspec-file-nul']);(R/'.gitignore').write_bytes(original)
 print(json.dumps({'passed':False,'failures':failures,'own_staging_cancelled':True,'original_gitignore_restored':True},ensure_ascii=False));raise SystemExit(2)
print(json.dumps({k:j[k] for k in ['passed','files','bytes','new_match_count','no_state','no_binary_or_archive','seconds']}),flush=True)
