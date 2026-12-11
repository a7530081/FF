import sys,io,json
sys.path.insert(0,'D:/Download/remake/work/e26/ref/tools')
import importlib
m=importlib.import_module('quest-battle-enemies_ref')
out=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8',errors='replace')
ids=[int(x) for x in sys.argv[1].split(',')]; S=set(ids)
gates={}
for i,o in m.rows('modules/quest_execution/data/objective_gates.jsonl.gz'):
    if o['quest_id'] in S: gates[o['gate_id']]=(i,o)
sap={}
for i,o in m.rows('modules/quest_dispatch/data/community_event_graph.jsonl.gz'):
    if o['quest_id'] in S: sap[o['quest_id']]=(i,o['source_path'])
R='D:/Download/remake/'
dr=json.load(open(R+'data/original-client/quests/data-ready-e25d.json',encoding='utf-8'))
# project event enemy groups by quest
pg={}
def walk(o):
    if isinstance(o,dict):
        if 'questId' in o and 'eventEnemyGroups' in o: pg[o['questId']]=o['eventEnemyGroups']
        for v in o.values(): walk(v)
    elif isinstance(o,list):
        for v in o: walk(v)
walk(dr)
for i,o in m.rows('modules/quest_execution/data/quest_progress_execution.jsonl.gz'):
    q=o['quest_id']
    if q not in S: continue
    out.write('### %d %s L%d sapphire=%s projGroups=%s\n'%(q,o['name_tc'],i,sap.get(q),[(g.get('seq'),g.get('kind'),len(g.get('members',[])),g.get('questionableSpawnType')) for g in pg.get(q,[])]))
    cseq={s['sequence'] for s in o['steps'] if s['interaction']=='Combat'}
    for s in o['steps']:
        if s['sequence'] not in cseq: continue
        f={}
        for c in s.get('remaining_consumers') or []:
            if c.get('known_step_fields'): f.update({k:v for k,v in c['known_step_fields'].items() if k not in('Position','AetheryteShortcut','Fly','StopDistance','Mount','AethernetShortcut')})
            if c.get('actor_id'): f['actor']=c['actor_id']
            if c.get('field') not in (None,'InteractionType','DataId','SkipConditions') and 'value' in c: f[c['field']]=c['value']
        g=[]
        for gid in s['gate_ids']:
            if gid in gates:
                gi,go=gates[gid]
                g.append({k:v for k,v in go.items() if k not in('field_scope','gate_id','quest_id','source','server_transition_proven','sequence','territory_id','quality_default_source')})
        out.write('  seq=%s %s %s gates=%s\n'%(s['sequence'],s['interaction'],json.dumps(f,ensure_ascii=False)[:300],json.dumps(g,ensure_ascii=False)[:700]))
out.flush()
