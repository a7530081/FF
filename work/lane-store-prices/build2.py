import json,re,collections,statistics
pg=json.load(open('cgw_pages.json',encoding='utf8'))
cat=json.load(open('cat616.json',encoding='utf-8-sig'))
en=json.load(open('names_en.json',encoding='utf8'))
fm=json.load(open('fc_match.json',encoding='utf8'))
URL='https://ffxiv.consolegameswiki.com/wiki/'
def url(t): return URL+t.replace(' ','_')
def ibox(c):
    m=re.search(r'\{\{\s*([A-Za-z ]+?)\s+infobox',c,re.I); return m.group(1).lower() if m else ''
def fld(c,k):
    m=re.search(r'\|\s*'+re.escape(k)+r'[ \t]*=[ \t]*([^\n]*)',c); return m.group(1).strip() if m else None
def norm(s): return re.sub(r'[^a-z0-9]','',s.lower().replace('*',''))
ITEMBOX={'minion','item','armor','accessory','weapon'}
item_idx=collections.defaultdict(list); coll_idx=collections.defaultdict(list); outfits={}; name_idx={}
for t,c in pg.items():
    ib=ibox(c); gt=fld(c,'id-gt'); name_idx.setdefault(norm(t),t)
    if ib in ITEMBOX and gt and gt.isdigit(): item_idx[int(gt)].append(t)
    if ib in ('mount','emote','hairstyle') and gt and gt.isdigit(): coll_idx[(ib,int(gt))].append(t)
    if ib=='outfit': outfits[t]=c
SLOTS=['mainhand','offhand','head','body','hands','legs','feet','earrings','necklace','bracelets','ring']
outfit_info={}
piece2outfit=collections.defaultdict(list)
for t,c in outfits.items():
    ob=fld(c,'obtain-by') or ''
    p=re.search(r'\{\{\s*[Oo]nlinestore\s*\|\s*([0-9.]+)',ob)
    pcs=[fld(c,s) for s in SLOTS]; pcs=[x for x in pcs if x]
    outfit_info[t]={'price':float(p.group(1)) if p else None,'pieces':pcs,'note':ob,'storeid':fld(c,'online-store-id')}
    for x in pcs: piece2outfit[norm(x)].append(t)
def all_prices(c):
    out=[]
    for m in re.finditer(r'\{\{\s*[Oo]nlinestore\s*\|\s*([0-9.]+|unknown)[^}]*\}\}([^\n]*)',c):
        out.append((m.group(1),m.group(2).strip()))
    if not out:
        for m in re.finditer(r'\{\{\s*[Oo]nlinestore\s*\}\}\s*\(\$([0-9.]+) /([^\n]*)',c): out.append((m.group(1),m.group(2).strip()))
    return out
def resolve_set(text):
    for l in re.findall(r'\[\[([^\]|#]+)',text):
        if l in outfit_info: return l
        n=name_idx.get(norm(l))
        if n in outfit_info: return n
    return None
rows={}
for x in cat:
    i=x['item']; cn=x['category']
    e=re.sub(r'^copy of ','',en.get(str(i),{}).get('en','')).replace('*','')
    f=fm.get(str(i)); fsrc=f['sources'] if f else []
    page=None; coll=None; pr=[]; acct=None
    if i in item_idx:
        page=item_idx[i][0]; pr=all_prices(pg[page])
        if 'account-wide' in pg[page].lower(): acct='account-wide'
    if f and f['fc_kind'] in ('mounts','emotes'):
        k=(f['fc_kind'][:-1],f['fc_id'])
        if k in coll_idx:
            coll=coll_idx[k][0]
            ob=fld(pg[coll],'obtain-by') or ''
            if not pr: pr=all_prices(ob)
            if 'account-wide' in ob.lower(): acct='account-wide'
    if not page and not coll:
        n=name_idx.get(norm(e)) if e else None
        if n and ibox(pg[n]) in ITEMBOX|{'outfit'}: page=n; pr=all_prices(pg[n])
    pr=[p for p in pr if p[0]!='unknown'] or pr
    opts=list(pr)
    def rank(p):
        t=p[1].lower()
        return 0 if 'sold individually' in t else (2 if ('bundle' in t or 'supply kit' in t or 'value' in t) else 1)
    pr=sorted(pr,key=rank)
    setname=None; set_price=None; pieces_total=None
    if page and cn=='outfit-piece':
        if pr: setname=resolve_set(pr[0][1])
        if not setname:
            cand=piece2outfit.get(norm(e)) or piece2outfit.get(norm(re.sub(r'^(pair of|set of) ','',e)))
            if not cand and page: cand=piece2outfit.get(norm(page))
            if cand: setname=cand[0]
    if not pr and cn=='outfit-piece':
        cand=piece2outfit.get(norm(e)) or piece2outfit.get(norm(re.sub(r'^(pair of|set of) ','',e)))
        if cand: setname=cand[0]
    if setname:
        oi=outfit_info[setname]; set_price=oi['price']; pieces_total=len(oi['pieces'])
    rows[i]=dict(item=i,tc_name=x['name'],category=cn,matched_name=e,page=page,coll=coll,raw=pr[:3],opts=opts[:4],acct=acct,
                 setname=setname,set_price=set_price,pieces_total=pieces_total,fsrc=fsrc[:3])
json.dump({'rows':rows,'outfit_info':outfit_info},open('build2_stage.json','w',encoding='utf8'),ensure_ascii=False)
st=collections.Counter()
for r in rows.values():
    has=bool(r['raw']) or r['set_price'] is not None
    st[(r['category'],has)]+=1
for k,v in sorted(st.items()): print(k,v)
