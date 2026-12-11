import json,sys
sys.stdout.reconfigure(encoding='utf-8')
d=json.load(open('blu-teachers.json',encoding='utf-8'))
for s in d['spells']:
    if s['status'] in('candidates-only','unresolved'):
        c=[g['en'] for g in (s.get('garlandNameCandidates') or [])]
        print(s['number'],s['enName'],'|',s['tcName'],'|',s['status'],'|',';'.join(c),'|',(s.get('sourceEN_T3') or '')[:60])
