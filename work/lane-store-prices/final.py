import json,re,collections,statistics
d=json.load(open('build2_stage.json',encoding='utf8'))
rows=d['rows']; oi=d['outfit_info']
fm=json.load(open('fc_match.json',encoding='utf8'))
URL='https://ffxiv.consolegameswiki.com/wiki/'
def url(t): return URL+t.replace(' ','_')
# ffxivcollect.com/p2w tables (fetched 2026-12-08)
P2W_M={'Hardy-Daytona':29.99,'Hovering Hot Pot':24,'His Royal Headness on Parade':24,'Crescent Moon':24,'Garlond GL-IS':37,'Shadow Wolf':24,'Set of Ceruleum Balloons':24,'Magicked Parasol':24,'Magicked Umbrella':24,'Mechanical Lotus':24,'Megashiba':24,'Papa Paissa':24,'Cruise Chaser':29.99,'Lunar Whale':42,'Chocobo Carriage':35.99,'Rubellite Carbuncle':24,'Kingly Peacock':24,'Spriggan Stonecarrier':24,'Sunspun Cumulus':12,'Magicked Carpet':24,'Fatter Cat':24,'SDS Fenrir':29.99,'Indigo Whale':29.99,'Red Hare':24,'Nezha Chariot':24,'Citrine Carbuncle':24,'Aquamarine Carbuncle':24,'Mystic Panda':24,'Fat Moogle':29.99,'Bennu':24,'Red Baron':12,'White Devil':12,'Sleipnir':24}
P2W_N={'Wind-up Yuffie':6.99,'Wind-up Red XIII':6.99,'Wind-up Rosa':6.99,'Wind-up Rydia':6.99,'Wind-up Edge':6.99,'Wind-up Aerith':6.99,'Wind-up Cloud':6.99,'Wind-up Tifa':6.99,'Wind-up Yuna':6.99,'Wind-up Lulu':6.99,'Wind-up Rikku':6.99,'Doman Magpie':5,'Panda Cub':5,'Wind-up Tataru':5,'Wind-up Alisaie':5,'Wind-up Urianger':5,'Wind-up Papalymo':5,'Wind-up Yda':5,"Wind-up Y'shtola":5}
def lc(m): return {k.lower():v for k,v in m.items()}
P2W_M=lc(P2W_M); P2W_N=lc(P2W_N)
# group sizes for component-priced bundles
grp=collections.Counter()
for r in rows.values():
    if r['raw'] and r['category']=='outfit-piece': grp[(r['setname'] or r['page'], r['raw'][0][0])]+=1
def promo_label(fsrc):
    s=' ; '.join(f'{a}:{b}' for a,b in fsrc)
    return s
out={}; unmatched=[]; conflicts=[]
for i,r in rows.items():
    cn=r['category']; fsrc=r['fsrc']
    price=None; src=None; tier='T3'; setn=r['setname']; is_set=False; pieces=None; note=[]
    if r['raw']:
        price=float(r['raw'][0][0]); src=url(r['page'] or r['coll'])
        txt=r['raw'][0][1]
        if cn=='outfit-piece':
            if setn:
                is_set=True
                pieces=r['pieces_total'] if (r['set_price'] is not None and abs(r['set_price']-price)<1e-9) else grp[(setn,r['raw'][0][0])]
                if r['set_price'] is not None and abs(r['set_price']-price)>1e-9:
                    note.append(f"page price {price:g} is a component of {setn} (full set ${r['set_price']:g}); {txt}")
            elif 'part of a set' in txt or 'set' in txt.lower(): is_set=True
        if cn=='emote' and r['page'] and 'Set' in (r['page'] or ''): is_set=True
    elif r['set_price'] is not None:
        price=r['set_price']; src=url(setn); is_set=True; pieces=r['pieces_total']
    if price is None:
        unmatched.append({'item':i,'tc_name':r['tc_name'],'category':cn,'matched_name':r['matched_name'],
            'ffxivcollect_sources':fsrc,'tried':['consolegameswiki onlinestore template dump (id-gt, name)','ffxivcollect.com p2w','ffxivcollect.com API sources']})
        out[str(i)]={'tc_name':r['tc_name'],'matched_name':r['matched_name'],'category':cn,'real_price':None,'currency':'USD',
                     'status':'not-store-item' ,'promo_sources':promo_label(fsrc),'tier':None,'confidence':'n/a'}
        continue
    acct=r['acct'] or 'not marked account-wide on wiki (store default: per-character)'
    conf='medium'
    # cross-check p2w
    chk=None
    if cn=='mount' and r['coll']:
        mname=fm[str(i)]['fc_name'].lower() if str(i) in fm and fm[str(i)] else None
        if mname in P2W_M: chk=P2W_M[mname]
    if cn=='mount' and chk is None and str(i) in fm and fm[str(i)]:
        mn=fm[str(i)]['fc_name'].lower()
        if mn in P2W_M: chk=P2W_M[mn]
    if cn=='minion' and str(i) in fm and fm[str(i)]:
        mn=fm[str(i)]['fc_name'].lower()
        if mn in P2W_N: chk=P2W_N[mn]
    if chk is not None:
        if abs(chk-price)<1e-9: conf='high'; note.append('agrees with ffxivcollect.com/p2w')
        else: conflicts.append({'item':i,'name':r['matched_name'],'cgw':price,'p2w':chk}); note.append(f'CONFLICT p2w ${chk:g}')
    elif r['acct']=='account-wide' or (r['raw'] and r['page'] and r['setname'] and r['set_price']==price): conf='high' if r['set_price']==price else 'medium'
    ev=[a for a,b in fsrc]
    status='store'
    texts=' '.join(b for a,b in fsrc)
    if fsrc and not any(b=='Online Store' for a,b in fsrc): status='promo-or-event-later-on-store'
    elif any(a!='Premium' for a,b in fsrc) : status='store+event'
    if r['raw'] and re.search(r'Acquired|Fan Fest|Reward|Attend|campaign',r['raw'][0][1],re.I): status='promo-or-event-later-on-store'
    out[str(i)]={'tc_name':r['tc_name'],'matched_name':r['matched_name'],'category':cn,'real_price':price,'currency':'USD',
        'per_character_or_account':acct,'is_set':is_set,'set_name':setn,'pieces':pieces,'source_url':src,'tier':'T3',
        'confidence':conf,'status':status,'notes':note,'all_price_lines_on_page':r.get('opts'),'ffxivcollect_sources':fsrc}
# per piece
for k,v in out.items():
    if v.get('real_price') is None: continue
    v['per_piece_usd']=round(v['real_price']/v['pieces'],3) if v.get('is_set') and v.get('pieces') else v['real_price']
json.dump({'meta':{'generated':'2026-12-08','currency_note':'USD list price (US store); GBP/EUR/JPY tiers in consolegameswiki Template:Onlinestore',
  'sources':['https://ffxiv.consolegameswiki.com/mediawiki/api.php (pages embedding Template:Onlinestore, 1691 pages)','https://ffxivcollect.com/p2w/mounts','https://ffxivcollect.com/p2w/minions','https://ffxivcollect.com/api/{mounts,minions,emotes,outfits,facewear}','https://raw.githubusercontent.com/xivapi/ffxiv-datamining/master/csv/en/Item.csv'],
  'official_store':'https://store.finalfantasyxiv.com/ffxivstore/en-us/ returned HTTP 503 (maintenance) on every attempt 2026-12-08; T2 not obtainable. Wiki template prices are transcribed from the official store.'},
  'items':out,'unmatched':unmatched,'conflicts':conflicts},open('prices.json','w',encoding='utf8'),ensure_ascii=False,indent=1)
# conversion
RATE=1000/24.0   # anchor: standard $24 mount = 1000 crystals
def cr(usd): return max(10,int(round(usd*RATE/10.0))*10)
means={}
for cn in ('mount','minion','emote','outfit-piece'):
    vs=[v for v in out.values() if v['category']==cn and v['real_price'] is not None and v['status'] in ('store','store+event')]
    key='per_piece_usd' if cn=='outfit-piece' else 'real_price'
    means[cn]=statistics.mean(v[key] for v in vs)
means['facewear']=means['outfit-piece']   # no store facewear found: single-piece cosmetic fallback
def kind(src):
    s=src.lower()
    if 'collector' in s: return 'collectors-edition'
    if 'pre-order' in s: return 'pre-order'
    if 'item code included' in s or 'soundtrack' in s or 'artbook' in s or 'figure' in s or 'plushie' in s or 'encyclopaedia' in s: return 'merch-code'
    if 'promotion' in s or 'campaign' in s or 'twitch' in s or 'recruit' in s or 'in-game item' in s: return 'campaign-promo'
    if 'fan fest' in s: return 'fan-festival'
    if 'yo-kai' in s or 'collaboration' in s: return 'collab-event'
    if 'feast' in s or 'pvp' in s: return 'pvp-reward'
    if 'exploration' in s or 'voyage' in s or 'gardening' in s or 'fisher' in s or 'kupo' in s or 'cosmic' in s or 'occult' in s or 'raid' in s or 'achievement' in s: return 'ingame-reward'
    return 'unknown/no-record'
for k,v in out.items():
    cn=v['category']
    if v['real_price'] is not None:
        usd=v['per_piece_usd']; v['proposed_crystals']=cr(usd); v['proposal_basis']='real price x rate'
    else:
        v['promo_kind']=kind(v.get('promo_sources',''))
        v['proposed_crystals']=cr(means[cn]); v['proposal_basis']=f'category mean ${means[cn]:.2f} (owner rule for gift/promo-only)'
json.dump({'meta':{'rate_crystals_per_usd':RATE,'anchor':'$24 standard mount = 1000','category_mean_usd':means},'items':out,'unmatched':unmatched,'conflicts':conflicts},open('prices.json','w',encoding='utf8'),ensure_ascii=False,indent=1)
print('means',means)
pk=collections.Counter((v['category'],v['promo_kind']) for v in out.values() if v['real_price'] is None)
for k,v in sorted(pk.items()): print(k,v)
tiers=collections.defaultdict(collections.Counter)
for v in out.values():
    if v['real_price'] is not None: tiers[v['category']][(v['real_price'],v['proposed_crystals'])]+=1
for cn,t in tiers.items(): print(cn,sorted(t.items()))
tot=sum(v['proposed_crystals'] for v in out.values()); print('total crystals if each item bought once',tot,'(old flat total per catalogue 152220 incl. sets)')
# stats
c=collections.Counter((v['category'],v['real_price'] is not None) for v in out.values())
print(sorted(c.items()))
print('conflicts',conflicts)
pc=collections.defaultdict(list)
for v in out.values():
    if v['real_price'] is not None and v['status']=='store': pc[v['category']].append(v)
for cn,vs in pc.items():
    print(cn,len(vs),'product prices',sorted(collections.Counter(x['real_price'] for x in vs).items()),'mean',round(statistics.mean(x['real_price'] for x in vs),2),'mean per piece',round(statistics.mean(x['per_piece_usd'] for x in vs),2))
print(collections.Counter(v['status'] for v in out.values() if v['real_price'] is not None))
print(collections.Counter(v['per_character_or_account'] for v in out.values() if v['real_price'] is not None))
