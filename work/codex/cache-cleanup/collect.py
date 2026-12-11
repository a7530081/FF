from pathlib import Path
import os,stat,json,re,ast,subprocess,collections,posixpath,time
R=Path(__file__).resolve().parents[3];O=Path(__file__).resolve().parent;start=time.monotonic()
protected={'state/original-client','state/server-v31'};records=[];links=[];errors=[];stack=[(R/'state','state')]
while stack:
 folder,rel=stack.pop()
 for e in os.scandir(folder):
  p=rel+'/'+e.name
  if p in protected:continue
  try:
   s=e.stat(follow_symlinks=False)
   if getattr(s,'st_file_attributes',0)&0x400 or stat.S_ISLNK(s.st_mode):links.append(p);continue
   if stat.S_ISDIR(s.st_mode):stack.append((Path(e.path),p))
   elif stat.S_ISREG(s.st_mode):records.append({'path':p,'bytes':s.st_size,'mtime_ns':s.st_mtime_ns})
  except OSError as ex:errors.append({'path':p,'type':type(ex).__name__})
(O/'state-metadata.local.json').write_text(json.dumps(records,ensure_ascii=False),encoding='utf-8')
base=['git','-c','safe.directory='+R.as_posix(),'-C',str(R)]
paths=subprocess.check_output(base+['ls-files','-z','--','src','tests','tools','work/original-client-run','work/e*','work/lane-*','Play-Original.ps1','Play.cmd','tools/Start-LocalGame.ps1','config']).decode().split('\0')
source={}
for p in paths:
 if not p or Path(p).suffix.lower() not in {'.py','.cs','.gd','.ps1','.sh','.cmd','.tscn','.tres','.json'}:continue
 if Path(p).suffix=='.json' and not p.startswith('config/'):continue
 try:
  if (R/p).stat().st_size>2*1024*1024:continue
  source[p]=(R/p).read_text(encoding='utf-8-sig')
 except (OSError,UnicodeError):continue
rootpat=re.compile(r'(state/(?:conversion-cache|asset-audit|assets\.sqlite|server-checks|reference-pack|encounter-ai-pack|test-work|side-bridge-build|cache|original-client-runs)(?:/[A-Za-z0-9_.{}*%+-]+)*)')
def category(p):
 if p.startswith(('src/Reimagined.OriginalFront/','src/Reimagined.Server/','src/Reimagined.Runs/','src/Reimagined.Combat/','src/Reimagined.Geometry/')) or (p.startswith('work/original-client-run/') and '/test_' not in p and '/sheets/' not in p):return 'runtime-source'
 if p.startswith('tests/') or (p.startswith('work/original-client-run/') and '/test_' in p):return 'test'
 if p.startswith(('src/Reimagined.Client/','tools/engine_route/')) or p in {'Play.cmd','tools/Start-LocalGame.ps1','tools/Check-Client.ps1'}:return 'legacy-client'
 if p.startswith('config/'):return 'data-binding'
 return 'tool'
refs=[]
def add(p,line,value,basis):
 value=value.replace('\\\\','/').replace('\\','/')
 for m in rootpat.finditer(value):
  target=m.group(1).rstrip('/');refs.append({'source':p,'line':line,'target':target,'category':category(p),'basis':basis})
for p,s in source.items():
 for lineno,line in enumerate(s.splitlines(),1):
  for m in re.finditer(r'''["']([^"'\r\n]{1,500})["']''',line):add(p,lineno,m.group(1),'literal path')
 if p.endswith('.py'):
  try:tree=ast.parse(s)
  except SyntaxError:continue
  env={'ROOT':'','PROJECT':'','WORK':'state/conversion-cache','CACHE':'state/conversion-cache'}
  def ev(n):
   if isinstance(n,ast.Constant) and isinstance(n.value,str):return n.value
   if isinstance(n,ast.Name):return env.get(n.id)
   if isinstance(n,ast.JoinedStr):
    values=[x.value if isinstance(x,ast.Constant) and isinstance(x.value,str) else '*' for x in n.values];return ''.join(values)
   if isinstance(n,ast.BinOp) and isinstance(n.op,(ast.Div,ast.Add)):
    a,b=ev(n.left),ev(n.right)
    if a is not None and b is not None:return posixpath.join(a,b) if isinstance(n.op,ast.Div) else a+b
   if isinstance(n,ast.Call):
    name=ast.unparse(n.func)
    if name in {'os.path.join','posixpath.join','Path','pathlib.Path'}:
     vs=[ev(x) for x in n.args]
     if vs and all(v is not None for v in vs):return posixpath.join(*vs)
   return None
  for _ in range(3):
   for n in ast.walk(tree):
    if isinstance(n,ast.Assign):
     val=ev(n.value)
     if val is not None:
      for t in n.targets:
       if isinstance(t,ast.Name):env[t.id]=val
  for n in ast.walk(tree):
   if isinstance(n,(ast.BinOp,ast.Call,ast.JoinedStr)):
    val=ev(n)
    if val:add(p,n.lineno,val,'static path expression; branch/read-write role requires review')
 # C# Path.Combine split literals.
 if p.endswith('.cs'):
  for m in re.finditer(r'Path\.Combine\(([^;]{0,700}?)\)',s,re.S):
   vals=re.findall(r'"([^"\r\n]+)"',m.group(1))
   if vals:add(p,s[:m.start()].count('\n')+1,'/'.join(vals),'Path.Combine literal fragments')
# Promote legacy tools that also generate required mainline navigation/district: they are not pure disposable render tools.
for ref in refs:
 if ref['category']=='legacy-client' and ref['source'].startswith('tools/engine_route/'):
  s=source[ref['source']]
  if ('navigation.json' in s and 'region.json' in s) or ('district.json' in s and 'write_json' in s):ref['category']='tool';ref['note']='legacy route tool also generates mainline runtime inputs'
# Deduplicate exact evidence; root-only references stay documented but cannot prove every descendant is read.
unique={(x['source'],x['line'],x['target'],x['category']):x for x in refs};refs=list(unique.values())
(O/'source-references.json').write_text(json.dumps(refs,ensure_ascii=False,indent=2),encoding='utf-8')
summary={'unprotected_state_files':len(records),'bytes':sum(x['bytes'] for x in records),'links_not_followed':links,'errors':errors,'source_files':len(source),'reference_records':len(refs),'protected_directories_not_entered':sorted(protected),'seconds':round(time.monotonic()-start,2),'handbook':subprocess.check_output(base+['rev-parse','FETCH_HEAD']).decode().strip()}
(O/'scan-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(summary))
