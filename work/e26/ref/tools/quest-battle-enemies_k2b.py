import sys,io,json
sys.path.insert(0,'D:/Download/remake/work/e26/ref/tools')
import importlib
m=importlib.import_module('quest-battle-enemies_ref')
out=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8',errors='replace')
ids=[int(x) for x in sys.argv[1].split(',')]; S=set(ids)
allq=len(sys.argv)>2
sap={}
for i,o in m.rows('modules/quest_dispatch/data/community_event_graph.jsonl.gz'):
    sap[o['quest_id']]=o['source_path'].split('/')[-1]
stat={}
for i,o in m.rows('modules/quest_execution/data/quest_progress_execution.jsonl.gz'):
    q=o['quest_id']
    if not allq and q not in S: continue
    cseq=sorted({s['sequence'] for s in o['steps'] if s['interaction']=='Combat'})
    if not cseq: continue
    if not allq: out.write('### %d %s L%d sapphire=%s\n'%(q,o['name_tc'],i,sap.get(q)))
    for sq in cseq:
        parts=[]
        for s in o['steps']:
            if s['sequence']!=sq: continue
            f={'t':s['interaction']}
            for c in s.get('remaining_consumers') or []:
                if c.get('consumer')=='authoritative_kill_count_and_spawn_credit':
                    f['kill']=c.get('enemy_ids'); 
                    if c.get('complex_targets'): f['complex']=c['complex_targets']
                if c.get('known_step_fields'):
                    k=c['known_step_fields']
                    for kk in('DataId','ItemId','Emote','Action'): 
                        if kk in k: f[kk]=k[kk]
                if c.get('actor_id'): f['actor']=c['actor_id']
                if c.get('field') in('EnemySpawnType','CompletionQuestVariablesFlags','DataId','ItemId') and 'value' in c: f[c['field'][:5]]=c['value']
            parts.append(f)
        types=[p['t'] for p in parts if p['t'] not in('WalkTo','AttuneAetheryte','Dive','Jump','WaitAtEnd','AttuneAethernetShard')]
        sp=[p.get('Enemy') for p in parts if p['t']=='Combat']
        ci=[i2 for i2,t in enumerate(types) if t=='Combat']
        after=[t for t in types[ci[-1]+1:]] ; before=[t for t in types[:ci[0]]]
        key=(tuple(sorted(set(sp))),'talk-after' if 'Interact' in after else '', 'x-before' if before else '')
        stat[key]=stat.get(key,0)+1
        if not allq: out.write('  seq %s: %s\n'%(sq,json.dumps(parts,ensure_ascii=False)[:900]))
if allq:
    for k,v in sorted(stat.items(),key=lambda kv:-kv[1]): out.write('%s %d\n'%(k,v))
out.flush()
