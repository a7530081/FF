import gzip,json,sys,math
L={3952090:(300.888,62.09,-197.889),3952281:(297.981,62.5,-237.569),3952286:(322.005,62.974,-201.107)}
f=gzip.open(sys.argv[1],'rt',encoding='utf-8')
for l in f:
    r=json.loads(l)
    if r['base_id']=='187' and r['zone_id']==140 and r['nid']==901:
        p=(r['x'],r['y'],r['z'])
        print(r['uuid'][:16],r['created_at'],r['_source_page_offset'],r['_source_item_index'],{k:round(math.dist(v,p),1) for k,v in L.items()})
