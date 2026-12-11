import sys,io,json
sys.path.insert(0,'D:/Download/remake/work/e26/ref/tools')
import importlib
m=importlib.import_module('quest-battle-enemies_ref')
out=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8',errors='replace')
ids=set(int(x) for x in sys.argv[1].split(','))
mode=sys.argv[2] if len(sys.argv)>2 else 'all'
if mode in('all','prog'):
  for i,o in m.rows('modules/quest_execution/data/quest_progress_execution.jsonl.gz'):
    if o['quest_id'] in ids:
        out.write('\n### %d %s status=%s scope=%s L%d\n'%(o['quest_id'],o['name_tc'],o['status'],o.get('scope'),i))
        for l in o['raw_listeners']:
            out.write('  lis slot%d raw=%s A=%s B=%s cond=%s/%s/%s vis=%s\n'%(l['slot'],l['listener_raw'],l['actor_spawn_seq'],l['actor_despawn_seq'],l['condition'],l['condition_type'],l['condition_value'],l['visible']))
        for t in o['raw_todos']:
            out.write('  todo %s\n'%json.dumps({k:v for k,v in t.items() if k not in('raw_field_binding','quest_id')},ensure_ascii=False)[:300])
        for s in o['steps']:
            out.write('  step %s\n'%json.dumps(s,ensure_ascii=False)[:700])
if mode in('all','vm'):
  seen=set()
  for pre in('all_scene_vm_','shared_scene_vm_'):
    for n in range(4):
      rel='modules/quest_dispatch/data/%s%d.jsonl.gz'%(pre,n)
      for i,o in m.rows(rel):
        if o['quest_id'] in ids:
            ms=o['original_VM'].get('methods') or {}
            hit=[k for k in ms if 'QuestBattle' in k or 'Duty' in k or 'Instance' in k or 'ContentFinder' in k]
            if hit:
                p=o['profile']; key=(o['quest_id'],o['scene_id'],p.get('sequence'),p.get('target_base_id'),pre)
                if key in seen: continue
                seen.add(key)
                out.write('VM %s L%d q%d scene%d seq=%s target=%s params=%s ret=%s hit=%s keycalls=%s\n'%(rel.split('/')[-1],i,o['quest_id'],o['scene_id'],p.get('sequence'),p.get('target_base_id'),p.get('scene_params'),o['original_VM'].get('return_values'),hit,json.dumps([k for k in o['original_VM'].get('key_calls',[]) if 'Battle' in k['method'] or 'Duty' in k['method']],ensure_ascii=False)[:300]))
out.flush()
