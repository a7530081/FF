import json,re,collections
pg=json.load(open('cgw_pages.json',encoding='utf8'))
tpl=collections.Counter()
rows={}
for t,c in pg.items():
    ms=re.findall(r'\{\{\s*[Oo]nlinestore\s*\|([^}]*)\}\}',c)
    gt=re.search(r'\|\s*id-gt\s*=\s*(\d+)',c)
    sid=re.search(r'\|\s*online-store-id\s*=\s*(\d+)',c)
    typ=re.match(r'\s*\{\{\s*([^|\n]+)',c)
    for m in ms: tpl[re.sub(r'\d+(\.\d+)?','N',m)]+=1
    rows[t]={'tpl':ms,'gt':int(gt.group(1)) if gt else None,'storeid':int(sid.group(1)) if sid else None,'infobox':typ.group(1).strip() if typ else None}
print(tpl.most_common(20))
print(collections.Counter(r['infobox'] for r in rows.values()).most_common(15))
print(sum(1 for r in rows.values() if r['gt']))
json.dump(rows,open('cgw_rows.json','w',encoding='utf8'),ensure_ascii=False)
