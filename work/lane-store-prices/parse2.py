import json,re,collections
pg=json.load(open('cgw_pages.json',encoding='utf8'))
cat=json.load(open('cat616.json',encoding='utf-8-sig'))
by={}
for t,c in pg.items():
    gt=re.search(r'\|\s*id-gt\s*=\s*(\d+)',c)
    if gt: by.setdefault(int(gt.group(1)),[]).append(t)
cnt=collections.Counter()
miss=collections.defaultdict(list)
for x in cat:
    h=by.get(x['item'])
    cnt[(x['category'],bool(h))]+=1
    if not h: miss[x['category']].append(x['item'])
for k,v in sorted(cnt.items()): print(k,v)
# show some armor page samples
shown=0
for t,c in pg.items():
    if c.lstrip().lower().startswith('{{armor infobox') and shown<2:
        print('=====',t); print(c[:1800]); shown+=1
