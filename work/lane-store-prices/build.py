import json,re,collections
pg=json.load(open('cgw_pages.json',encoding='utf8'))
cat=json.load(open('cat616.json',encoding='utf-8-sig'))
en=json.load(open('names_en.json',encoding='utf8'))
fm=json.load(open('fc_match.json',encoding='utf8'))
URL='https://ffxiv.consolegameswiki.com/wiki/'
def url(t): return URL+t.replace(' ','_')
def infobox(c):
    m=re.match(r'\s*\{\{\s*([^|\n}]+)',c); return (m.group(1).strip().lower() if m else '')
def fld(c,k):
    m=re.search(r'\|\s*'+re.escape(k)+r'\s*=\s*([^\n]*)',c); return m.group(1).strip() if m else None
ITEMBOX={'minion infobox','item infobox','armor infobox','accessory infobox','weapon infobox'}
item_idx=collections.defaultdict(list); coll_idx=collections.defaultdict(list)
outfit_pages={}
for t,c in pg.items():
    ib=infobox(c); gt=fld(c,'id-gt')
    if ib in ITEMBOX and gt and gt.isdigit(): item_idx[int(gt)].append(t)
    if ib in ('mount infobox','emote infobox','hairstyle infobox') and gt and gt.isdigit(): coll_idx[(ib.split()[0],int(gt))].append(t)
    if ib=='outfit infobox': outfit_pages[t]=c
def prices(txt):
    out=[]
    for m in re.finditer(r'\{\{\s*[Oo]nlinestore\s*\|\s*([0-9.]+|unknown)[^}]*\}\}([^\n]*)',txt):
        out.append((m.group(1),m.group(2).strip()))
    return out
def purchase(c):
    m=re.search(r'===\s*Purchase\s*===(.*?)(?=\n===|\n==[^=])',c,re.S)
    return m.group(1) if m else ''
fc_kind={'mount':'mount','minion':'minion','emote':'emote'}
rows={};stat=collections.Counter()
for x in cat:
    i=x['item']; cn=x['category']
    e=re.sub(r'^copy of ','',en.get(str(i),{}).get('en','')).replace('*','')
    f=fm.get(str(i))
    fsrc=f['sources'] if f else []
    ptxt=[]; page=None; acct=None; cpage=None
    if i in item_idx:
        page=item_idx[i][0]; ptxt=prices(purchase(pg[page]))
    if cn in ('mount','minion','emote') and f and f['fc_kind'] in ('mounts','minions','emotes'):
        k=(f['fc_kind'][:-1],f['fc_id'])
        if k in coll_idx:
            cpage=coll_idx[k][0]; ob=fld(pg[cpage],'obtain-by') or ''
            pp=prices(ob)
            if pp:
                if not ptxt: ptxt=pp
                acct='account-wide' if 'account-wide' in ob.lower() else ('per-character' if 'single' in ob.lower() else None)
    r={'item':i,'tc_name':x['name'],'category':cn,'matched_name':e,'cgw_page':page,'cgw_collection_page':cpage,'raw':ptxt,
       'fc_sources':fsrc[:2]}
    rows[i]=r
    stat[(cn,'price' if ptxt else 'none')]+=1
json.dump(rows,open('build_stage1.json','w',encoding='utf8'),ensure_ascii=False)
for k,v in sorted(stat.items()): print(k,v)
for cn in ['outfit-piece']:
    n=0
    for i,r in rows.items():
        if r['category']==cn and n<40:
            n+=1; print(i,r['matched_name'],r['cgw_page'],r['raw'])

