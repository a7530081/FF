import json,sys,glob,re
sys.stdout.reconfigure(encoding='utf-8')
d=json.load(open('blu-teachers.json',encoding='utf-8'))['spells']
cand={}  # spell enName -> set of mob names
for s in d:
    if s['status'] in('candidates-only','unresolved'):
        cand.setdefault(s['enName'],set()).update(g['en'] for g in (s.get('garlandNameCandidates') or []))
acq={}
for f in sorted(glob.glob('ge/raw/spells-*.json')):
    for e in json.load(open(f,encoding='utf-8')):
        for sec,rows in e['acq'].items():
            if sec.endswith('Mob'):
                for r in rows: acq.setdefault(e['p'],set()).add(r.split(' @ ')[0])
allm=set()
for s in cand.values(): allm|=s
for s in acq.values(): allm|=s
ov=set(json.load(open('ge/overlap-names.json',encoding='utf-8')))
print(len(allm),len(ov),len(allm|ov),len(allm-ov))
json.dump({'blu':sorted(allm),'ov':sorted(ov),'bluOnly':sorted(allm-ov)},open('ge/monlists.json','w',encoding='utf-8'),ensure_ascii=False)
print(sorted(allm-ov))
