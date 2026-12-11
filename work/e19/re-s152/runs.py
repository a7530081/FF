import json,sys
for f in sys.argv[1:]:
    d=json.load(open(f,encoding='utf-8'))['payload']
    if isinstance(d,str): d=json.loads(d)
    runs=d['runs']; items=runs.items() if isinstance(runs,dict) else [(r.get('id'),r) for r in runs]
    print('==',f)
    for rid,r in items:
        own=r.get('characterId') or ''
        if not str(own).startswith('companion-'): continue
        ab=r.get('abilities') or {}
        print(' ',rid[:90], r.get('jobId'), r.get('buildId'), 'lvl',r.get('permanentLevelAtEntry'), r.get('phase'), r.get('mode'), 'abil',len(ab), 'quests',len(r.get('abilityQuestsAtEntry') or []))
