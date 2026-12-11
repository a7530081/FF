import json,glob,collections,os
for f in sorted(glob.glob('data/original-client/spawns/*.json')):
    d=json.load(open(f,encoding='utf-8'))
    lv=collections.Counter(); hp={}
    for g in d['ambient']:
        for p in g['points']: lv[p['level']]+=1
        for r in (g.get('hp') or {}).get('value') or []:
            if len(r['distinctMaxHp'])==1: hp.setdefault(r['level'],set()).add(r['maxMaxHp'])
    print(os.path.basename(f), min(lv), max(lv), sum(lv.values()), {k:sorted(v) for k,v in sorted(hp.items()) if k in (1,5,10,15,20,30,40,50)})
