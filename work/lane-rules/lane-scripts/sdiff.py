import sys, collections
def load(p):
    d={};cur=None
    for l in open(p,encoding='utf-8',errors='replace'):
        l=l.rstrip('\n')
        if l.startswith('# supported'): continue
        if l.startswith('# '): cur=l[2:]; d[cur]=[]; continue
        d[cur].append(l)
    return d
a=load(sys.argv[1]); b=load(sys.argv[2])
for k in sys.argv[3:]:
    print('==',k,len(a[k]),len(b[k])); n=0
    for i,(x,y) in enumerate(zip(a[k],b[k])):
        if x!=y:
            print(i,'A:',x[:200],'\n   B:',y[:200]); n+=1
            if n>=4: break
