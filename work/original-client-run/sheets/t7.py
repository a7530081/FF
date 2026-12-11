from _s import *
S={1003053:'Alphinaud',1003054:'Alisaie',1004145:'Alphinaud',1004146:'Alisaie',1004626:'Alphinaud',1004627:'Alisaie',1007684:'Alisaie',1007685:'Alisaie'}
Q=rd('Quest')
hits={}
for k,v in Q.rows.items():
    for c,x in v.items():
        if isinstance(x,int) and x in S: hits.setdefault(x,[]).append((k,v['Column0'],c))
for x,l in hits.items(): print(x,S[x],[(a,b,c) for a,b,c in l][:6])
