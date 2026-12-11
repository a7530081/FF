"""Sequential, cached fetch of Garland mob docs (level<=50, or '??' level in ARR field zones).
args: browse.json core.json outdir"""
import json,sys,time,urllib.request,urllib.error,pathlib
src,core,out=sys.argv[1],sys.argv[2],pathlib.Path(sys.argv[3]); out.mkdir(exist_ok=True)
loc=json.load(open(core,encoding='utf-8'))['locationIndex']
def mx(l):
    try: return max(int(x) for x in l.split(' - '))
    except: return None
def arr(m):
    z=loc.get(str(m['z']));return bool(z) and z.get('parentId') in (22,23,24,25,26)
ids=[m['i'] for m in json.load(open(src,encoding='utf-8'))['browse'] if (mx(m['l']) is not None and mx(m['l'])<=50) or (mx(m['l']) is None and arr(m))]
fail=out/'_failures.txt'
n=0
for i in ids:
    f=out/f'{i}.json'
    if f.exists(): continue
    url=f'https://www.garlandtools.org/db/doc/mob/en/2/{i}.json'
    ok=False
    for a in range(3):
        try:
            req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
            f.write_bytes(urllib.request.urlopen(req,timeout=30).read()); ok=True; break
        except urllib.error.HTTPError as e:
            if e.code==404: break
            time.sleep(2)
        except Exception as e:
            time.sleep(2)
    if not ok:
        with open(fail,'a') as fh: fh.write(f'{i}\n')
    n+=1; time.sleep(0.3)
print('done',n,'of',len(ids))
