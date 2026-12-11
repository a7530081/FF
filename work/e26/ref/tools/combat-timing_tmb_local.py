# Cross-check: local raw .tmb copies in the project's conversion cache vs reference tmb_files (sha256) and tmb_events (C011/C067 raw_time).
import gzip,json,sys,os,hashlib,struct,glob
ref=sys.argv[1]; loc=sys.argv[2]
files={}
for p in glob.glob(os.path.join(loc,'**','*.tmb'),recursive=True):
    b=open(p,'rb').read(); files.setdefault(hashlib.sha256(b).hexdigest(),(p,b))
print('local distinct tmb',len(files))
refsha={}
for l in gzip.open(ref+'/data/tmb_files.jsonl.gz','rt',encoding='utf-8'):
    r=json.loads(l)
    if r['asset_sha256'] in files: refsha[r['asset_path']]=r['asset_sha256']
print('reference tmb paths whose sha256 equals a local file:',len(refsha))
ev={}
for l in gzip.open(ref+'/data/tmb_events.jsonl.gz','rt',encoding='utf-8'):
    r=json.loads(l)
    if r['asset_path'] in refsha and r['opcode'] in('C011','C067','C006'): ev.setdefault(r['asset_path'],[]).append((r['opcode'],r['raw_time']))
def local_events(b):
    out=[]
    for tag in(b'C011',b'C067',b'C006'):
        i=0
        while True:
            i=b.find(tag,i)
            if i<0: break
            size,idv,t=struct.unpack_from('<IHH',b,i+4)
            if size in(0x14,0x18,0x1c,0x10): out.append((tag.decode(),t))
            i+=4
    return sorted(out)
ok=bad=0
for path,sha in sorted(refsha.items()):
    le=local_events(files[sha][1]); re_=sorted(ev.get(path,[]))
    m=le==re_; ok+=m; bad+=(not m)
    if not m or 'thm_black' in path or 'cnj_white' in path or 'bt_swd' in path: print(('OK  ' if m else 'DIFF'),path,'local',le,'ref',re_)
print('C011/C067/C006 (opcode,time) lists equal: %d, differ: %d'%(ok,bad))
