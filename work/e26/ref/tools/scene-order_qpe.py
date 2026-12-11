"""print steps of quest_progress_execution for given quests (reference, read-only)"""
import gzip,json,sys
REF='D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/'
want={int(x) for x in sys.argv[1:]}
with gzip.open(REF+'modules/quest_execution/data/quest_progress_execution.jsonl.gz','rt',encoding='utf8') as f:
    for i,l in enumerate(f,1):
        d=json.loads(l)
        if d['quest_id'] in want:
            print('==',d['quest_id'],d['name_tc'],'line',i,'status',d['status'],'keys',sorted(d.keys()))
            for s in d.get('steps',[]):
                rc=[]
                for c in s.get('remaining_consumers') or []:
                    rc.append({k:c[k] for k in ('actor_id','consumer','field','value') if k in c})
                print('  seq',s.get('sequence'),s.get('interaction'),json.dumps(rc,ensure_ascii=False)[:700])
