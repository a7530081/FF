import json,sys,os
root='D:/Download/remake/data/jobs'
cats=['blackmage-v31','archer-starter','conjurer-starter','marauder-starter','job-promotions']
gen={}
def g(job):
    j=job.lower()
    if j not in gen:
        gen[j]={a['id']:a for a in json.load(open(f'{root}/generated/{j}/actions.json',encoding='utf-8'))['actions']}
    return gen[j]
out=open('D:/Download/remake/work/engine_jobs/level_diff.txt','w',encoding='utf-8')
keys={'potency':'potency','comboPotency':'comboPotency','dotPotency':'dotPotency','healPotency':'healPotency'}
for c in cats:
    d=json.load(open(f'{root}/{c}.json',encoding='utf-8'))
    for a in d['abilities']:
        gp=a.get('gameplay',{})
        for aid in a.get('sourceActionIds',[]):
            for job in a['jobIds']:
                ga=g(job).get(aid)
                if not ga: out.write(f"{a['id']} {job} {aid} MISSING in generated\n"); continue
                br=ga['parsed']['levelBrackets']
                for k in keys:
                    vals=[(b['fromLevel'],b['toLevel'],b['values'].get(k,{}).get('value')) for b in br]
                    if k in gp or any(v for _,_,v in vals):
                        out.write(f"{a['id']:28s} {job} {aid:6d} {k:12s} cat={gp.get(k)} gen={[(f,t,v) for f,t,v in vals if v is not None]} sheet: cast={ga['sheet']['castSeconds']} recast={ga['sheet']['recastSeconds']} cd={ga['sheet']['cooldownGroup']} ch={ga['sheet']['maxCharges']} lvl={ga['sheet']['unlockLevel']} cat.cast={gp.get('castSeconds')} cat.cd={gp.get('cooldownSeconds')}\n")
