import gzip,json,sys,math,collections
targets=[ # (label, base, territory, pos)
 ('65613s5',726,155,(-181.645,219.796,446.459)),
 ('65613s5b',3122,155,(-186.781,221.089,432.439)),
 ('65768s1',3572,134,(-188.446,30.719,-685.177)),
 ('65768s3',3573,135,(491.066,68.138,-198.485)),
 ('66039s1',187,140,(300.888,62.09,-197.889)),
 ('69407s1',55,156,None),
 ('69407s1x',61,156,None),
]
bases={t[1] for t in targets}
hits=collections.defaultdict(list)
f=gzip.open(sys.argv[1],'rt',encoding='utf-8')
for l in f:
    r=json.loads(l)
    try: b=int(r['base_id'])
    except: continue
    if b not in bases: continue
    for lab,tb,tt,pos in targets:
        if b==tb and r['zone_id']==tt:
            d=None
            if pos: d=math.dist(pos,(r['x'],r['y'],r['z']))
            hits[lab].append((d if d is not None else -1,r['nid'],r['extra'].get('Singular_en'),round(r['x'],1),round(r['y'],1),round(r['z'],1),r['created_at']))
for lab in hits:
    H=sorted(hits[lab])
    c=collections.Counter(h[1] for h in H)
    print('==',lab,len(H),dict(c))
    for h in H[:12]: print('  ',h)
    if lab.startswith('69407'):
        cc=collections.Counter((h[1],h[2]) for h in H); print('  ',cc)
