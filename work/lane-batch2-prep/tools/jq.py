import json,glob
for f in sorted(glob.glob('work/lane-jobquests/out/jobquests-*.json')):
    d=json.load(open(f,encoding='utf8'))
    if f.endswith('ACN-SMN-SCH.json'):
        print(list(d)); 
        qs=d['quests'] if 'quests' in d else None
        print(type(qs), len(qs)); q=qs[0]; print(list(q)); print(json.dumps({k:q[k] for k in q if k not in ('steps',)},ensure_ascii=False)[:1500])
    qs=d.get('quests',[])
    print(f.split('jobquests-')[1],[(q['questId'],q['level'],q.get('name')) for q in qs if q['level']<=1][:8])
u=json.load(open('work/lane-jobquests/out/unlock-rules.json',encoding='utf8'))
print(json.dumps(u['baseClasses'],ensure_ascii=False)[:1500]); print(json.dumps(u['classUnlockSources'],ensure_ascii=False)[:1800]); print(json.dumps(u['startingLevels'],ensure_ascii=False)[:300]);print(u['guildJoinScriptNote'][:500])
