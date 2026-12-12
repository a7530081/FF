import gzip,json,sys,math
T={5330180:(3572,134,(-188.446,30.719,-685.177)),5330182:(3573,135,(491.066,68.138,-198.485)),5330171:(3572,137,(516.685,9.476,351.125)),5330175:(3573,139,(209.217,-2.07,260.332)),5330179:(3572,180,(-76.967,64.501,-241.56)),
   'p901':(187,140,(300.888,62.09,-197.889))}
f=gzip.open(sys.argv[1],'rt',encoding='utf-8')
for l in f:
    r=json.loads(l)
    try: b=int(r['base_id'])
    except: continue
    for k,(tb,tt,p) in T.items():
        if b==tb and r['zone_id']==tt:
            d=math.dist(p,(r['x'],r['y'],r['z']))
            if k!='p901' or r['nid']==901:
                print(k,round(d,2),r['nid'],r['extra'].get('Singular_en'),r['map_id'],r['uuid'][:16],r['created_at'],r['_source_page_offset'],r['_source_item_index'])
