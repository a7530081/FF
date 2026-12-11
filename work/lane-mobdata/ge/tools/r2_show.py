import json,sys
sys.stdout.reconfigure(encoding='utf-8')
c=json.load(open('coverage.json',encoding='utf8'))
for k in ['overlapNames','overlapCovered','overlapCoveredWithContent','overlapNotFetchedAfterRound2','round2Pages','round2Pages404','round2PagesEmpty','pagesEmpty','ambiguousEnglishNames','actionRows','actionRowsMappedToLocalId','hpSamples']:
    print(k, c.get(k) if not isinstance(c.get(k),dict) else len(c[k]))
h=json.load(open('hp-ge.json',encoding='utf8'))
for b,v in h['comparisonByBand'].items():
    print(b,{k:v[k] for k in v if k!='rows'}); 
    for r in v['rows']: print('   ',r)
print('--- ranges')
for s in h['samples']:
    if s['class']!='exact': print(s['monster'],s['levelLo'],s['levelHi'],s['hpLo'],s['hpHi'],s['class'],s['ordinaryFieldCandidate'],s['hasFateRows'],s['round'])
print('--- exact non-ordinary')
for s in h['samples']:
    if s['class']=='exact' and not s['ordinaryFieldCandidate']: print(s['monster'],s['levelLo'],s['hpLo'],s['locationContext'][:1])
