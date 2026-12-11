import json,sys
sys.stdout.reconfigure(encoding='utf-8')
d=json.load(open('rotations.json',encoding='utf-8'))
job=sys.argv[1]; lvs=[int(x) for x in sys.argv[2:]]
for b in d['jobs'][job]['brackets']:
    if b['level_min'] in lvs or not lvs:
        print('==',b['id'],b['level_min'],b['level_max'],'src',b['source_bracket'],'aoe>=',b['aoe_min_targets'])
        print(' owned:',[(e['name_tc'],e['level']) for e in b['actions'] if not e['role_action']])
        for k in ('st_priority','aoe_priority','burst'):
            for e in b[k]: print(' ',k[:3],e['action_id'],e['name_tc'],'|',e['condition'][:110])
        print(' opener',[ (s['name_tc']) for s in b['opener']][:14])
        print(' res',[(e['name_tc'],e['condition'][:60]) for e in b['resources']['rules']][:4])
