"""Build a fail-closed native housing staff shop catalogue by exact table keys."""
from collections import Counter,defaultdict
from pathlib import Path
import hashlib
import json
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[4]
sys.path.insert(0,str(ROOT/'work/codex/systems/solo-round2'))
from native import rows
def read(path):return json.loads(path.read_bytes())
def save(name,obj):(HERE/name).write_text(json.dumps(obj,ensure_ascii=False,indent=1)+'\n',encoding='utf8')

def build():
    housing=rows('HousingEmploymentNpcList',['Race','MaleENpcBase','FemaleENpcBase'])
    staff=defaultdict(list)
    for (n,sub),r in housing.items():
        for field in ('MaleENpcBase','FemaleENpcBase'):
            if r[field]:
                staff[r[field]].append(dict(group=n,sub=sub,role=field,race=r['Race']))
    assert len(staff)==193 and len({(r['group'],r['sub']) for arr in staff.values() for r in arr})==115
    nf=['ENpcData[%d]'%i for i in range(32)]
    npc=rows('ENpcBase',nf,set(staff))
    gf=['Quest','FestivalId','FestivalPhase','Unknown2']
    gil=rows('GilShop',gf)
    pre=rows('PreHandler',['Target','UnlockQuest','Unknown1','Unknown2'])
    topic=rows('TopicSelect',['Shop[%d]'%i for i in range(10)]+['Unknown0','Unknown1','Unknown2'])
    results=[]
    def follow(base,handler,steps,openFields,seen):
        if handler in seen:raise ValueError(('cycle',handler))
        if handler in gil:
            gates=openFields+['GilShop.'+k for k,v in gil[handler].items() if v]
            results.append(dict(base=base,shop=handler,path=steps,block=gates))
        elif handler in pre:
            p=pre[handler]
            gates=openFields+['PreHandler.'+k for k,v in p.items() if k!='Target' and v]
            if p['Target']:follow(base,p['Target'],steps+[['PreHandler',handler,'Target',p['Target']]],gates,seen|{handler})
        elif handler in topic:
            t=topic[handler]
            gates=openFields+['TopicSelect.'+k for k,v in t.items() if k.startswith('Unknown') and v]
            for k,v in t.items():
                if k.startswith('Shop[') and v:follow(base,v,steps+[['TopicSelect',handler,k,v]],gates,seen|{handler})
    for base,n in npc.items():
        for k,v in n.items():
            if v:follow(base,v,[['ENpcBase',base,k,v]],[],set())
    ids={r['shop'] for r in results}
    fields=['Item','IsHQ','Unknown_70_1','Unknown_70_2','QuestRequired[0]','QuestRequired[1]','AchievementRequired','Unknown1','StateRequired','Patch']
    products=rows('GilShopItem',fields,ids)
    item=rows('Item',['Name','PriceMid','StackSize','IsUnique','AlwaysCollectable'],{r['Item'] for r in products.values() if r['Item']})
    artifact={s['shop']:s for s in read(ROOT/'data/original-client/items/shops.json')['shops']}
    allowed={};uncertain=Counter();allRows=[]
    for sid in sorted(ids):
        src=artifact.get(sid)
        if not src:raise ValueError(('missing projected shop',sid))
        subToIndex={r['sub']:i for i,r in enumerate(src['items'])}
        assert len(subToIndex)==len(src['items'])
        accepted=[]
        for (shop,sub),p in sorted(products.items()):
            if shop!=sid or not p['Item']:continue
            iid=p['Item'];it=item[iid];i=subToIndex.get(sub)
            projected=src['items'][i] if i is not None else {}
            reasons=[k for k in fields[1:] if p[k] and not (k=='StateRequired' and p[k]==100)]
            if not any(r['shop']==sid and set(r['block'])<= {'GilShop.Unknown2','PreHandler.Unknown1'} for r in results):reasons.append('no-open-seller-path')
            if src.get('questGate') or src.get('festival'):reasons.append('project-shop-gate')
            if projected.get('item')!=iid or projected.get('price')!=it['PriceMid'] or projected.get('name')!=it['Name']:reasons.append('project-mismatch')
            if projected.get('rawCols') and not any(p[k] for k in fields[1:]):reasons.append('unknown-projection-columns')
            if not it['Name'] or it['PriceMid']<=0 or it['StackSize']<=0:reasons.append('unresolved-item')
            if it['IsUnique'] or it['AlwaysCollectable']:reasons.append('special-inventory')
            facts=dict(shop=sid,sub=sub,index=i,item=iid,price=it['PriceMid'],name=it['Name'],stateRequired=p['StateRequired'])
            if reasons:uncertain.update(reasons)
            else:accepted.append(facts)
            allRows.append(dict(**facts,blocked=reasons,nativeNonzero={k:p[k] for k in fields[1:] if p[k]}))
        allowed[sid]=accepted
    paths=[r for r in results if set(r['block'])<= {'GilShop.Unknown2','PreHandler.Unknown1'} and allowed[r['shop']]]
    allow=dict(staticAvailable=0,requiresAuthoritativeOffer=True,requiresGilShopUnknown2Proof=True,requiresItemStateProof=True,requiresExactHandlerPathProof=True,sellers={str(base):sorted({r['shop'] for r in paths if r['base']==base}) for base in sorted({r['base'] for r in paths})},
               shops={str(k):v for k,v in allowed.items() if v})
    allow['paths']=[dict(base=r['base'],shop=r['shop'],route=r['path'],required=r['block']) for r in paths]
    for choice in allow['paths']:
        route=choice['route']
        details=[dict(sheet=s,row=n,unknown1=pre[n]['Unknown1'],unlockQuest=pre[n]['UnlockQuest']) for s,n,k,v in route if s=='PreHandler']
        choice['preHandler']=details
        choice['shopUnknown2']=gil[choice['shop']]['Unknown2']
        choice['routeId']=hashlib.sha256(json.dumps([route,details,choice['shopUnknown2']],sort_keys=True,separators=(',',':')).encode()).hexdigest()
    save('allowed.json',allow)
    from exdio import EXD
    sheets=['HousingEmploymentNpcList','ENpcBase','TopicSelect','PreHandler','GilShop','GilShopItem','Item']
    headers={n:hashlib.sha256((EXD/(n+'.exh')).read_bytes()).hexdigest() for n in sheets}
    source=ROOT/'data/original-client/items/shops.json'
    assert len(ids)==57 and len(allRows)==1345
    assert all('GilShop.Unknown2' in r['block'] for r in results)
    assert all(r['stateRequired']!=0 for r in allRows)
    save('evidence.json',dict(headerSHA256=headers,shopsJsonSHA256=hashlib.sha256(source.read_bytes()).hexdigest(),
                             staff=staff,paths=results,shopFields={k:gil[k] for k in sorted(ids)},lines=allRows,blockedReasonCounts=uncertain))
    print('staff',len(staff),'shops',len(ids),'paths',len(results),'eligible sellers shops lines',len(allow['sellers']),len(allow['shops']),sum(map(len,allow['shops'].values())),'all lines',len(allRows),'gate-type',Counter(tuple(r['block']) for r in results))
    return allow
if __name__=='__main__':build()
