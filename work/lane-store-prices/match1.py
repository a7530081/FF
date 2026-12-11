import json,collections
cat=json.load(open('cat616.json',encoding='utf-8-sig'))
en=json.load(open('names_en.json',encoding='utf8'))
fc={}
for n in ['mounts','minions','emotes','outfits','facewear','orchestrions','hairstyles']:
    fc[n]=json.load(open(f'fc_{n}.json',encoding='utf8'))['results']
byitem={}
for n,rs in fc.items():
    for r in rs:
        ids=[r.get('item_id')]
        if n=='outfits':
            ids+= [i['id'] for i in r.get('items',[])]
        for i in ids:
            if i: byitem.setdefault(i,[]).append((n,r))
res={}
stat=collections.Counter()
for c in cat:
    i=c['item']
    hit=byitem.get(str(i)) or byitem.get(i)
    if not hit:
        stat[(c['category'],'nomatch')]+=1; res[i]=None; continue
    n,r=hit[0]
    srcs=[(s['type'],s['text']) for s in r.get('sources',[])]
    prem=[s for s in srcs if s[0]=='Premium']
    stat[(c['category'],'prem' if prem else 'other:'+(srcs[0][0] if srcs else 'none'))]+=1
    res[i]={'fc_kind':n,'fc_id':r['id'],'fc_name':r['name'],'sources':srcs,'outfit_pieces':len(r.get('items',[])) if n=='outfits' else None}
json.dump(res,open('fc_match.json','w',encoding='utf8'),ensure_ascii=False)
for k,v in sorted(stat.items()): print(k,v)
