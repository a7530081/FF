import json,glob,sys
sys.stdout.reconfigure(encoding='utf-8')
c=json.load(open('coverage.json',encoding='utf8'));m=c['overlapNotFetched'];print(len(m));print(m[:40]);print(m[-20:])
raw=[]
for f in glob.glob('raw/mobs-*.json'):
  for e in json.load(open(f,encoding='utf8')):
    if e.get('locMore'): raw.append(e['p'])
print(len(raw),raw)
print([n for n in m if 'maljaa' in n or 'Amalj' in n])
print(c['pagesEmpty'],c['pages404'])
