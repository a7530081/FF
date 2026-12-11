import json,sys
root='D:/Download/remake/data/jobs'
cats=['blackmage-v31','archer-starter','conjurer-starter','marauder-starter','job-promotions']
by_action={}
for c in cats:
    for a in json.load(open(f'{root}/{c}.json',encoding='utf-8'))['abilities']:
        for x in a.get('sourceActionIds',[]): by_action.setdefault(x,[]).append(a['id'])
out=open('D:/Download/remake/work/engine_jobs/actions_by_job.txt','w',encoding='utf-8')
for job in sys.argv[1:]:
    d=json.load(open(f'{root}/generated/{job}/actions.json',encoding='utf-8'))
    out.write(f'== {job} {len(d["actions"])}\n')
    for a in sorted(d['actions'],key=lambda a:(a['sheet']['unlockLevel'] or 999,a['id'])):
        s=a['sheet'];f=a['flags']
        br=a['parsed']['levelBrackets']
        vals=';'.join(f"{b['fromLevel']}-{b['toLevel']}:"+','.join(f"{k}={v['value']}" for k,v in b['values'].items()) for b in br if b['values'])
        out.write(f"{a['id']:6d} L{s['unlockLevel']} {a['owner']['abbr']} {'GCD' if s['gcd'] else 'oGCD'} cat={s['actionCategory']['name']} cast={s['castSeconds']} recast={s['recastSeconds']} cdg={s['cooldownGroup']} ch={s['maxCharges']} rng={s['rangeMeters']} er={s['effectRangeMeters']} ct={s['castType']} role={f['roleAction']} lb={f['limitBreakTier']} cond={f['conditionalOnly']} combo={s['comboPredecessor']} keep={s['preservesCombo']} cost={s['primaryCost']} | {a['name']} | {by_action.get(a['id'],'')} | {vals}\n")
        for b in br:
            out.write(f"        [{b['fromLevel']}-{b['toLevel']}] {b['text'][:400]}\n")
