import json,glob
CLS=['THM','CNJ','GLA','PGL','MRD','ACN','ARC']
PHYS={'GLA':0,'PGL':0,'MRD':0,'ARC':1}
ab=[]
for f in glob.glob('data/jobs/*-starter.json'):
    ab+=json.load(open(f,encoding='utf8'))['abilities']
def est(c,L):
    gc=[];og=0
    for a in ab:
        g=a.get('gameplay') or {}
        if c not in a.get('jobIds',[]) or a.get('minPermanentLevel',1)>L or not g.get('potency'): continue
        if g.get('healPotency') and not g.get('element'): continue
        if g.get('ogcd'):
            cd=g.get('cooldownSeconds') or 60
            og+=g['potency']/max(cd,1)
        else:
            t=max(2.5,g.get('castSeconds') or 0)
            pot=g['potency']+(g.get('dotPotency') or 0)*0
            gc.append((pot/t,a['id'],g.get('manaCost',0)))
    best=max(gc)[0] if gc else 0
    auto=(80 if PHYS.get(c)==1 else 90)/3.0 if c in PHYS else 0
    return best+og+auto,(max(gc)[1] if gc else None)
if __name__=='__main__':
    for c in CLS: print(c,[ (L,round(est(c,L)[0],1),est(c,L)[1]) for L in (1,5,10,20,30,40,50)])
