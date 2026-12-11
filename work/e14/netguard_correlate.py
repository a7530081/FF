import re,collections,sys
src=sys.argv[1]
L=open(src,encoding='utf-8').read().splitlines()
print(L[0])
last={}; agg=collections.Counter(); wvt=collections.Counter()
for l in L[1:]:
    m=re.match(r"seq=(\d+) (\w+) tid=(\d+) ret=(\S+) (.*?) str='(.*?)' stack",l)
    if not m: continue
    seq,name,tid,ret,extra,s=m.groups()
    if name=='WinVerifyTrust':
        last[tid]=(ret.split('+')[0],s[-45:],extra); wvt[(ret.split('+')[0],extra)]+=1
    elif name=='CryptRetrieveObjectByUrlW':
        host=s.split('/')[2] if s.startswith('http') else s[:30]
        agg[last.get(tid,('?','?','?'))+(extra,host)]+=1
print('WinVerifyTrust callers (module, original flags): count'); [print('  %4d %s'%(v,k)) for k,v in wvt.most_common()]
print('URL retrievals grouped by the preceding WinVerifyTrust on the same thread:'); [print('  %4d %s'%(v,k)) for k,v in sorted(agg.items())]
