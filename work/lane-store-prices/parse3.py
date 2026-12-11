import json,re,collections
pg=json.load(open('cgw_pages.json',encoding='utf8'))
cat=json.load(open('cat616.json',encoding='utf-8-sig'))
en=json.load(open('names_en.json',encoding='utf8'))
fm=json.load(open('fc_match.json',encoding='utf8'))
def norm(s): return re.sub(r'[^a-z0-9]','',s.lower().replace('*',''))
tit={norm(t):t for t in pg}
by={}
for t,c in pg.items():
    gt=re.search(r'\|\s*id-gt\s*=\s*(\d+)',c)
    if gt: by.setdefault(int(gt.group(1)),[]).append(t)
for cname in ['minion','mount','emote','outfit-piece']:
    print('=====',cname)
    for x in cat:
        if x['category']!=cname or x['item'] in by: continue
        e=en.get(str(x['item']),{}).get('en','')
        e2=re.sub(r'^copy of ','',e)
        f=fm.get(str(x['item']))
        t=tit.get(norm(e2))
        print(x['item'],x['name'],'|',e,'|',('NAME->'+t) if t else '-', '|FC:',(f['sources'][0] if f and f['sources'] else f))
