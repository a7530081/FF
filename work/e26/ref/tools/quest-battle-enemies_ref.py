# read-only reader for reference jsonl.gz ; usage: script keys <relpath> | grep <relpath> <field>=<val>[,..] [maxchars]
import gzip,json,sys,io
R='D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/'
def rows(rel):
    p=R+rel
    f=gzip.open(p,'rt',encoding='utf-8') if p.endswith('.gz') else open(p,encoding='utf-8')
    with f:
        for i,l in enumerate(f,1):
            l=l.strip()
            if l: yield i,json.loads(l)
def get(o,path):
    for k in path.split('.'):
        if isinstance(o,dict): o=o.get(k)
        else: return None
    return o
if __name__=='__main__':
    cmd,rel=sys.argv[1],sys.argv[2]
    out=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8',errors='replace')
    if cmd=='keys':
        n=0
        for i,o in rows(rel):
            n+=1
            if n==1: out.write(json.dumps(o,ensure_ascii=False)[:int(sys.argv[3]) if len(sys.argv)>3 else 1500]+'\n')
        out.write('rows=%d\n'%n)
    elif cmd=='grep':
        f,v=sys.argv[3].split('=',1); vs=set(v.split(','))
        mx=int(sys.argv[4]) if len(sys.argv)>4 else 2000
        for i,o in rows(rel):
            if str(get(o,f)) in vs: out.write('L%d %s\n'%(i,json.dumps(o,ensure_ascii=False)[:mx]))
    out.flush()
