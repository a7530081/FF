# join the project's K2 steps (definitions-e25d.json: step with eventEnemy kills AND targetEnpc) with the reference Questionable route
import sys,io,json
sys.path.insert(0,'D:/Download/remake/work/e26/ref/tools')
import importlib
m=importlib.import_module('quest-battle-enemies_ref')
out=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8',errors='replace')
K2=[65589,65900,66002,66154,66157,66311,66314,66335,66422,66446,66726,69398,69419,65994,66629,66630,66637,67249,67255,65800,66604,66605,66606,67225,66601,67562,65682,65768]
R='D:/Download/remake/'
defs={}
for fn in ('definitions-e25d.json','definitions-e25c.json'):
    for q in json.load(open(R+'data/original-client/quests/'+fn,encoding='utf-8'))['quests']:
        defs.setdefault(q['questId'],q)
route={}
for i,o in m.rows('modules/quest_execution/data/quest_progress_execution.jsonl.gz'):
    if o['quest_id'] in K2:
        by={}
        for s in o['steps']:
            e={'t':s['interaction']}
            for c in s.get('remaining_consumers') or []:
                if c.get('consumer')=='authoritative_kill_count_and_spawn_credit':
                    e['kill']=list(c.get('enemy_ids') or [])+[x.get('DataId') for x in (c.get('complex_targets') or [])]
                if c.get('actor_id'): e['actor']=c['actor_id']
                if c.get('field')=='EnemySpawnType': e['spawn']=c.get('value')
            by.setdefault(s['sequence'],[]).append(e)
        route[o['quest_id']]=(i,by)
out.write('| 任務 | 專案 K2 步驟：seq／對話目標／事件敵人 Base(Level 列) | 路線同序列（R10 列） | Base 相符 | 樣式 |\n|---|---|---|---|---|\n')
for q in K2:
    d=defs.get(q)
    if not d: out.write('| %d | （definitions 無此任務） | | | |\n'%q); continue
    k2=[s for s in d['steps'] if any(k.get('eventEnemy') for k in s.get('kills',[])) and s.get('targetEnpc')]
    li,by=route.get(q,(None,{}))
    if not k2: out.write('| %d %s | （無 K2 步驟：%s） | L%s | | |\n'%(q,d['name'],[(s['seq'],s['type'],len(s.get('targetEnpc',[])),sum(1 for k in s.get('kills',[]) if k.get('eventEnemy'))) for s in d['steps'] if s.get('kills')],li)); continue
    for s in k2:
        bases=sorted({k['bnpcBaseId'] for k in s['kills'] if k.get('eventEnemy')})
        rows=[k['eventEnemy']['levelRow'] for k in s['kills'] if k.get('eventEnemy')]
        tg=[t['enpcBaseId'] for t in s['targetEnpc']]
        rs=by.get(s['seq'],[])
        comb=[e for e in rs if e['t']=='Combat']; inter=[e.get('actor') for e in rs if e['t']=='Interact']
        rk=sorted({x for e in comb for x in (e.get('kill') or []) if x})
        sp=sorted({e.get('spawn') for e in comb if e.get('spawn')})
        if not comb: pat='路線此序列無 Combat（%s）'%[e['t'] for e in rs]
        elif inter: pat='進區／先打，之後 Interact %s%s'%(inter,'（=專案對話目標）' if set(inter)&set(tg) else '（≠專案對話目標）')
        else: pat='只有 Combat，無後續 Interact'
        match='是' if rk and set(bases)<=set(rk) else ('部分' if set(bases)&set(rk) else ('—' if not rk else '否'))
        out.write('| %d %s | seq %s／%s／%s (%s) | L%s：Combat kill=%s %s | %s | %s |\n'%(q,d['name'],s['seq'],tg,bases,rows,li,rk,sp,match,pat))
out.flush()
