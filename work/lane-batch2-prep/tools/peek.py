import json,sys
p=sys.argv[1]; d=json.load(open(p,encoding='utf8'))
def sh(x,depth=0,maxd=int(sys.argv[2]) if len(sys.argv)>2 else 2):
    if isinstance(x,dict):
        print(' '*depth+'{',len(x),'keys}', list(x)[:25])
        if depth//2<maxd:
            for k in list(x)[:6]:
                print(' '*depth+' '+str(k)+':'); sh(x[k],depth+2)
    elif isinstance(x,list):
        print(' '*depth+'[',len(x),']')
        if x and depth//2<maxd: sh(x[0],depth+2)
    else: print(' '*depth+repr(x)[:120])
sh(d)
