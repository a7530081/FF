import os,stat,json,time,collections,heapq,re,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]; OUT=Path(__file__).resolve().parent
PROTECTED=('state/original-client','state/server-v31')
def protected(p):return any(p==q or p.startswith(q+'/') for q in PROTECTED)
def red(s):return re.sub(r'(?i)([a-z]:[\\/]Users[\\/])[^\\/\s"\']+',r'\1<user>',s)
def save(n,v): (OUT/n).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
def reparse(st):return bool(getattr(st,'st_file_attributes',0)&0x400) or stat.S_ISLNK(st.st_mode)
records=[]; directories=[]; links=[]; errors=[]; start=time.monotonic()
for top in ('config','data','state'):
 stack=[(ROOT/top,top)]
 while stack:
  directory,rel=stack.pop(); directories.append(rel)
  try:
   with os.scandir(directory) as it:
    for e in it:
     p=rel+'/'+e.name
     try:
      st=e.stat(follow_symlinks=False)
      if reparse(st):links.append({'path':red(p),'protected':protected(p)});continue
      if stat.S_ISDIR(st.st_mode):stack.append((Path(e.path),p))
      elif stat.S_ISREG(st.st_mode):records.append({'path':p,'bytes':st.st_size,'mtime':st.st_mtime,'protected':protected(p)})
     except OSError as ex:errors.append({'path':red(p),'error_type':type(ex).__name__})
  except OSError as ex:errors.append({'path':red(rel),'error_type':type(ex).__name__})
# protected records retained in memory for totals only; never serialize their names.
groups={}
for rel in directories:
 if len(rel.split('/'))<=3 and not (protected(rel) and rel not in PROTECTED):groups[rel]={'path':red(rel),'files':0,'bytes':0,'extensions':collections.Counter(),'largest':[],'oldest':None,'newest':None,'protected':protected(rel)}
for f in records:
 parts=f['path'].split('/')
 for depth in range(1,min(3,len(parts)-1)+1):
  key='/'.join(parts[:depth]);g=groups.get(key)
  if not g:continue
  g['files']+=1;g['bytes']+=f['bytes']
  if g['protected']:continue
  # no protected descendant names are exposed even through a parent top-10.
  if f['protected']:
   g['extensions']['[protected: metadata totals only]']+=1;continue
  g['extensions'][Path(f['path']).suffix.lower() or '[no extension]']+=1
  g['oldest']=min(g['oldest'] or f['mtime'],f['mtime']);g['newest']=max(g['newest'] or f['mtime'],f['mtime'])
  candidate=(f['bytes'],f['path'])
  if len(g['largest'])<10:heapq.heappush(g['largest'],candidate)
  elif candidate>g['largest'][0]:heapq.heapreplace(g['largest'],candidate)
for g in groups.values():g['extensions']=dict(g['extensions']);g['largest']=[{'path':red(p),'bytes':s} for s,p in sorted(g['largest'],reverse=True)]
save('metadata.json',{'evidence':'MEASURED-static','groups':list(groups.values()),'links_not_followed':links,'errors':errors,'protected_policy':'Only file counts and bytes; no names/extensions/content exported for protected subtrees.','metadata_seconds':round(time.monotonic()-start,2)})
# Local manifest excludes protected filenames. Never upload it wholesale.
save('manifest.local.json',[f for f in records if not f['protected']])
print(json.dumps({'phase':'metadata','files':len(records),'groups':len(groups),'links':len(links),'errors':len(errors),'seconds':round(time.monotonic()-start,2)}),flush=True)
