import gzip,json,sys,math
# label: (base, territory, pos)
T=json.loads(sys.argv[2])
f=gzip.open(sys.argv[1],'rt',encoding='utf-8')
for l in f:
    r=json.loads(l)
    for k,(tb,tt,p) in T.items():
        if r['base_id']==str(tb) and r['zone_id']==tt:
            d=math.dist(p,(r['x'],r['y'],r['z']))
            if d<60: print(k,round(d,2),r['nid'],r['extra'].get('Singular_en'),r['map_id'],r['uuid'][:16],r['created_at'],r['_source_page_offset'],r['_source_item_index'])
