import gzip,json,sys
REF='D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/'
q=int(sys.argv[1]); n=int(sys.argv[2])
with gzip.open(REF+'modules/quest_execution/data/quest_progress_execution.jsonl.gz','rt',encoding='utf8') as f:
    for l in f:
        d=json.loads(l)
        if d['quest_id']==q:
            print(json.dumps(d['steps'][n],ensure_ascii=False)[:3000]); print(json.dumps(d.get('transition_requirements'),ensure_ascii=False)[:1200]); break
with gzip.open(REF+'modules/quest_execution/data/objective_gates.jsonl.gz','rt',encoding='utf8') as f:
    k=0
    for l in f:
        d=json.loads(l)
        if d['quest_id']==q:
            k+=1
            if k<=3: print(json.dumps(d,ensure_ascii=False)[:900])
    print('gates',k)
