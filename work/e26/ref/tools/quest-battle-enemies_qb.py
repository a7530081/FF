import sys,io,json
sys.path.insert(0,'D:/Download/remake/work/e26/ref/tools')
import importlib
m=importlib.import_module('quest-battle-enemies_ref')
out=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8',errors='replace')
ids=set(int(x) for x in sys.argv[1].split(','))
D='modules/enemies/data/'
for i,o in m.rows(D+'quest_battle_dossiers.jsonl.gz'):
    if o['quest_battle_id'] in ids:
        o2={k:v for k,v in o.items() if k not in('nonempty_slots','action_candidates','spawn_link_ids')}
        out.write('DOSSIER L%d %s\n'%(i,json.dumps(o2,ensure_ascii=False)[:900]))
        out.write('  slots: '+' '.join('%s=%s'%(s.get('symbol'),s.get('value')) for s in o['nonempty_slots'])+'\n')
        out.write('  spawn_links=%d\n'%len(o['spawn_link_ids']))
for i,o in m.rows(D+'quest_battle_spawn_links.jsonl.gz'):
    if o['quest_battle_id'] in ids:
        out.write('LINK L%d qb%d %s inst=%s base=%s name=%s %s lv%s terr=%s layer=%s pos=%s nonpop=%s unamb=%s\n'%(i,o['quest_battle_id'],o['symbol'],o['instance_id'],o['bnpc_base_id'],o['bnpc_name_id'],o.get('name_tw'),o['level'],o['legacy_territory_code'],o['legacy_layer'],[round(x,2) for x in o['position_xyz_y_vertical']],o['spawn_candidate']['nonpop'],o['unambiguous_instance_match']))
for i,o in m.rows(D+'legacy_quest_script_audit.jsonl.gz'):
    if o['quest_battle_id'] in ids:
        out.write('AUDIT L%d qb%d %s empty=%s nconst=%d\n'%(i,o['quest_battle_id'],o['file'],o['empty_callbacks'],len(o['constants'])))
out.flush()
