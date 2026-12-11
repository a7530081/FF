import sys,io,json
sys.path.insert(0,'D:/Download/remake/work/e26/ref/tools')
import importlib
m=importlib.import_module('quest-battle-enemies_ref')
out=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8',errors='replace')
ids=set(int(x) for x in sys.argv[1].split(','))
only=sys.argv[2] if len(sys.argv)>2 else None
def flds(s):
    r={}
    for c in s.get('remaining_consumers') or []:
        k=c.get('known_step_fields')
        if k: r.update(k)
        if c.get('actor_id'): r['actor_id']=c['actor_id']
        if c.get('field') in('DialogueChoices','ComplexCombatData','KillEnemyDataIds','EnemySpawnType','CompletionQuestVariablesFlags','ItemId','Emote','SkipConditions') and 'value' in c: r[c['field']]=c['value']
    return r
for i,o in m.rows('modules/quest_execution/data/quest_progress_execution.jsonl.gz'):
    if o['quest_id'] in ids:
        out.write('### %d %s status=%s L%d src=%s\n'%(o['quest_id'],o['name_tc'],o['status'],i,(o['steps'][0]['source']['source_path'] if o['steps'] else None)))
        if not only:
          for l in o['raw_listeners']:
            out.write('  lis slot%d raw=%s seqA=%s seqB=%s cond=%s vis=%s\n'%(l['slot'],l['listener_raw'],l['actor_spawn_seq'],l['actor_despawn_seq'],l['condition'],l['visible']))
        for s in o['steps']:
            f=flds(s)
            if only and only not in json.dumps(s): continue
            f.pop('Position',None); 
            if 'SkipConditions' in f: f.pop('SkipConditions')
            out.write('  step seq=%s %s gates=%d ptr=%s %s\n'%(s['sequence'],s['interaction'],len(s['gate_ids']),s['source']['source_pointer'],json.dumps(f,ensure_ascii=False)[:600]))
out.flush()
