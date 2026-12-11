import json,glob,collections
keys=collections.Counter();n=0
for f in glob.glob('data/jobs/*-starter.json'):
    d=json.load(open(f,encoding='utf8'))
    for a in d['abilities']:
        g=a.get('gameplay') or {}
        keys.update(g.keys())
print(keys.most_common(60))
d=json.load(open('data/jobs/conjurer-starter.json',encoding='utf8'))
for a in d['abilities'][:12]: print(a['id'],a['minPermanentLevel'],a['category'],json.dumps(a.get('gameplay'),ensure_ascii=False)[:300])
print([ (b['id'] if 'id' in b else list(b)) for b in d['builds']][:3])
