import sys,json
sys.stdout.reconfigure(encoding='utf8')
sys.path.insert(0,'D:/Download/remake/work/lane-dmg-research/tools')
from gear_compare import *
import killsim as ks
T=rec['THM']
def pool(kinds):
    ids=set()
    if 'shop' in kinds: ids|={x['item'] for x in T['shopGear']}
    if 'quest' in kinds:
        for q in T['classQuestAndJobQuestRewards']:
            ids|={x['item'] for x in q['items']}
    if 'dungeon' in kinds: ids|={x['item'] for x in T['otherSources'] if x.get('dungeon')}
    ids.add(T['starterWeapon']['item'])
    return ids
print('otherSources keys', set(k for x in T['otherSources'] for k in x))
def pick(L,ids):
    ab=['THM','BLM'] if L>=30 else ['THM']
    out={}
    for i in ids:
        r=rows[i]
        if not r.get('slots') or r['lvEquip']>L: continue
        if r.get('restrict',1) not in (0,1): continue
        if not allowed(r,ab): continue
        for s in r['slots']:
            if s>12: continue
            sc=(r.get('mag',0),stat(r,4)) if s==0 else (stat(r,4),r['ilvl'])
            k=SLOTN[s]
            if k not in out or sc>out[k][0]: out[k]=(sc,i)
    return [v[1] for v in out.values()]
for L in (10,20,30,40,50):
    for name,kinds in (('shop+quest, INT-ranked',('shop','quest')),('shop+quest+dungeon, INT-ranked',('shop','quest','dungeon'))):
        ids=pick(L,pool(kinds)); s=summarize(ids,'THM')
        k,fa,fw=ks.k_of(L,s['main'],s['wd'],105 if L<30 else 115)
        n,t=ks.kill(L,k,ks.HP[L])
        wid=[i for i in ids if 0 in rows[i]['slots']]
        print(f"Lv{L} {name:34s} slots={s['n']} INT={s['main']:3d} WD={s['wd']:2d} k={k:.3f} -> {n} casts {t:.1f}s weapon={rows[wid[0]]['name']} il{rows[wid[0]]['ilvl']}")
