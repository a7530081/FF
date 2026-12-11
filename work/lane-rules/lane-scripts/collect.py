import hashlib,os,shutil,sys
root='.'
base={}
for l in open('baseline.sha256',encoding='utf-8'):
    h,_,p=l.rstrip('\r\n').partition(' *'); base[p]=h
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
changed=[];new=[]
cur=set()
for top in ['src','tests','data','config','work/engine_jobs']:
    for d,ds,fs in os.walk(top):
        ds[:]=[x for x in ds if x not in('bin','obj')]
        for f in fs:
            p=os.path.join(d,f).replace(chr(92),'/'); cur.add(p)
            if p in base:
                if sha(p)!=base[p]: changed.append(p)
            else: new.append(p)
missing=[p for p in base if p not in cur and os.path.exists(p)==False]
print('CHANGED');[print(' ',p) for p in changed]
print('NEW');[print(' ',p) for p in new]
print('MISSING',missing)
if len(sys.argv)>1:
    shutil.rmtree('changed',ignore_errors=True)
    for p in changed+new:
        q=os.path.join('changed',p); os.makedirs(os.path.dirname(q),exist_ok=True); shutil.copy2(p,q)
