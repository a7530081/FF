import json,sys,io,os
out=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8',errors='replace')
R='D:/Download/remake/'
rec=json.load(open(R+'work/quest-data/cache/records.json',encoding='utf-8'))
for q in sys.argv[1].split(','):
    d=json.load(open(R+'data/original-client/quests/scenes/%s.json'%q,encoding='utf-8'))
    out.write('### %s keys=%s\n'%(q,[k for k in d.keys()]))
    for k,v in d.items():
        if k not in('interactions',) and 'attle' in json.dumps(v): out.write('  top.%s: %s\n'%(k,json.dumps(v,ensure_ascii=False)[:700]))
    for m in d['interactions']:
        a=m.get('actor') or {}
        sc=[(s['scene'],s.get('role'),('QB%s'%((s.get('startsQuestBattle') or {}).get('questBattleId')) if s.get('startsQuestBattle') else '')) for s in m['scenes']]
        out.write('  seq=%s actor=%s(%s,%s) head=%s conf=%s completes=%s scenes=%s sQB=%s\n'%(m['sequence'],a.get('id'),a.get('listenerKind'),a.get('name'),m.get('headScene'),m.get('confidence'),m.get('completesStep'),sc,m.get('startsQuestBattle')))
    r=rec[q]
    out.write('  listeners: %s\n'%json.dumps([(l.get('listener'),l.get('seqFrom',l.get('actorSpawnSeq')),l.get('seqTo',l.get('actorDespawnSeq'))) for l in r['listenerParamsRaw']])[:600])
    out.write('  lkeys %s\n'%list(r['listenerParamsRaw'][0].keys()))
    for b in r['questBattles']: out.write('  QB %s entryScenes=%s\n'%(b['questBattleId'],b['entryScenes']))
    for s in r['steps']: out.write('  step seq=%s type=%s actors=%s\n'%(s.get('seq'),s.get('type'),json.dumps(s.get('actors') or s.get('targets'),ensure_ascii=False)[:200]))
out.flush()
