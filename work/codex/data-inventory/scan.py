import json,re,os,time,collections,stat,ast
from pathlib import Path
R=Path(__file__).resolve().parents[3];O=Path(__file__).resolve().parent
files=json.loads((O/'manifest.local.json').read_text(encoding='utf-8'));start=time.monotonic()
TEXT={'.json','.jsonl','.md','.txt','.log','.err','.yml','.yaml','.xml','.config','.sql','.csv','.tsv','.py','.cs','.gd','.html','.gltf','.csproj','.props','.targets','.editorconfig','.sh','.ps1'}
patterns={
 'private-key':re.compile(r'-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY'),
 'service-token-shape':re.compile(r'(?:\bgh[pousr]_[A-Za-z0-9]{20,}|\bgithub_pat_[A-Za-z0-9_]{20,}|\bsk-[A-Za-z0-9_-]{20,}|\bAKIA[A-Z0-9]{16})'),
 'jwt-shape':re.compile(r'\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}'),
 'credential-field':re.compile(r'''(?i)["'](?:password|passwd|pwd|secret|token|access_token|refresh_token|api[_-]?key|authorization)["']\s*[:=]\s*["'][^"'\r\n]{4,}'''),
 'session-field':re.compile(r'''(?i)["'](?:session[_-]?id|session[_-]?token|sid)["']\s*[:=]'''),
 'account-field':re.compile(r'''(?i)["'](?:account|account[_-]?id|username|user[_-]?name|email|e-mail|login[_-]?id)["']\s*[:=]'''),
 'email-shape':re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b'),
 'windows-user-path':re.compile(r'(?i)[a-z]:[\\/]+Users[\\/]+[^\\/\s"<>]+'),
 'ipv4-shape':re.compile(r'(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])')}
def red(s):return re.sub(r'(?i)([a-z]:[\\/]Users[\\/])[^\\/\s"\']+',r'\1<user>',s)
def dump(n,v):(O/n).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
findings=[];binary=[];oversize=[];skipped=[];errors=[];text_files=0;read_bytes=0; changed=[]
for i,f in enumerate(files):
 p=f['path'];n=f['bytes'];ext=Path(p).suffix.lower()
 if n>50*1024*1024:oversize.append({'path':red(p),'bytes':n,'over_100MiB':n>100*1024*1024})
 # Never open known binary payloads: no value in scanning terrain meshes/media for textual credentials.
 if ext not in TEXT:
  binary.append({'path':red(p),'bytes':n,'kind':'non-text-or-unknown-extension','basis':'extension only; content not opened'})
  continue
 if n>50*1024*1024:
  skipped.append({'path':red(p),'bytes':n,'reason':'text over 50 MiB; owner decision, no content read'});continue
 kinds=set();tail='';enc='utf-8';failed=False
 try:
  st=os.lstat(R/p)
  if getattr(st,'st_file_attributes',0)&0x400 or stat.S_ISLNK(st.st_mode):skipped.append({'path':red(p),'reason':'became reparse point'});continue
  if st.st_size!=n or st.st_mtime!=f['mtime']:changed.append(red(p))
  with open(R/p,'rb') as h:
   first=h.read(8192);read_bytes+=len(first)
   if first.startswith((b'\xff\xfe',b'\xfe\xff')):enc='utf-16'
   elif b'\x00' in first:binary.append({'path':red(p),'bytes':n,'kind':'binary-content','basis':'NUL in header'});continue
   h.seek(0)
   import codecs
   decoder=codecs.getincrementaldecoder(enc)(errors='strict')
   while True:
    b=h.read(1024*1024)
    if not b:
     decoder.decode(b'',final=True);break
    read_bytes+=len(b);s=tail+decoder.decode(b)
    for kind,pat in patterns.items():
     if kind not in kinds and pat.search(s):kinds.add(kind)
    tail=s[-2048:]
  text_files+=1
 except UnicodeDecodeError:
  failed=True;binary.append({'path':red(p),'bytes':n,'kind':'non-UTF8/UTF16-or-binary','basis':'strict decoding failed; not classified clean'})
 except OSError as ex:failed=True;errors.append({'path':red(p),'error_type':type(ex).__name__})
 if kinds:findings.append({'path':red(p),'types':sorted(kinds),'bytes':n,'complete':not failed})
 if i%2500==0:
  dump('scan-progress.local.json',{'processed':i,'total':len(files),'read_bytes':read_bytes,'seconds':round(time.monotonic()-start,1)})
  print(json.dumps({'processed':i,'text':text_files,'seconds':round(time.monotonic()-start,1)}),flush=True)
dump('scan-findings.json',{'evidence':'MEASURED-static heuristic, no matched values retained','findings':findings,'errors':errors,'changed_during_scan':changed,'text_files_scanned':text_files,'bytes_read':read_bytes,'seconds':round(time.monotonic()-start,2),'skipped_text':skipped,'protected_content_reads':0})
dump('nontext.json',binary);dump('large-files.json',oversize)
print(json.dumps({'done':True,'text_scanned':text_files,'findings_files':len(findings),'binary_or_unknown':len(binary),'large_files':len(oversize),'skipped_text':len(skipped),'errors':len(errors),'seconds':round(time.monotonic()-start,2)}),flush=True)
