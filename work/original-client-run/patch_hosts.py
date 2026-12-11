import sys,hashlib
src,dst=sys.argv[1],sys.argv[2]
d=bytearray(open(src,'rb').read())
hosts=['neolobby%02d.ffxiv.com'%i for i in list(range(1,13))+[98]]+['config-dl.ffxiv.com','dctravel.ffxiv.com','frontier.ffxiv.com']
n=0
for h in hosts:
    u=h.encode('utf-16le'); r='127.0.0.1'.encode('utf-16le'); r=r+b'\0'*(len(u)-len(r))
    i=d.find(u)
    while i>=0:
        d[i:i+len(u)]=r; n+=1; i=d.find(u,i+1)
a=b'companion-stg-config-upload.staging.finalfantasyxiv.com'
r=b'127.0.0.1'+b'/'*(len(a)-9)
i=d.find(a)
while i>=0:
    d[i:i+len(a)]=r; n+=1; i=d.find(a,i+1)
open(dst,'wb').write(d)
print('patched',n,hashlib.sha256(d).hexdigest()[:16])
