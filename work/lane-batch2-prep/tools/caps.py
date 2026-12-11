import json,glob,collections
def load(p): return json.load(open(p,encoding='utf8'))
plan=load('work/lane-msq/out/msq-2.0-plan.json'); pb={q['questId']:q for q in plan['quests']}
sc=load('work/lane-batch2-prep/out/scope.json')
jq={}
for f in glob.glob('work/lane-jobquests/out/jobquests-*.json'):
    for q in load(f)['quests']: jq[q['questId']]=q
recs=load('work/quest-data/cache/records.json')
def counts(ids,label,use_plan):
    qc=collections.defaultdict(set); sc_=collections.Counter()
    for qid in ids:
        if use_plan:
            q=pb[qid]
            for s in q['steps']:
                kinds={s['kind']}|set(s.get('alsoKinds',[]))
                for k in kinds: sc_[k]+=1; qc[k].add(qid)
                for c in s.get('capabilities',[]): sc_['cap:'+c]+=1; qc['cap:'+c].add(qid)
                if s['handOverItems']: sc_['hand-over(derived)']+=1; qc['hand-over(derived)'].add(qid)
                if s['cutscenes']: sc_['cutscene']+=1; qc['cutscene'].add(qid)
            if q['rewards'].get('choiceItems'): sc_['reward-choice']+=1; qc['reward-choice'].add(qid)
            if q['questBattles']: qc['quest-battle(derived)'].add(qid)
        else:
            q=jq[qid]; r=recs[str(qid)]
            for s in q['steps']:
                k=s.get('kind') or s.get('type'); sc_[k]+=1; qc[k].add(qid)
            for c in q['capabilities']: qc['cap:'+c].add(qid); sc_['cap:'+c]+=1
            if r['rewards']['optionalItems']: sc_['reward-choice']+=1; qc['reward-choice'].add(qid)
            if r['questBattles']: qc['quest-battle(derived)'].add(qid)
            if any(sm.get('cutscenes') for sm in r.get('scenesSummary',[])): qc['cutscene(any scene)'].add(qid)
    print('==',label,len(ids),'quests')
    for k in sorted(qc): print(' ',k,'steps' ,sc_.get(k,'-'),'quests',len(qc[k]))
counts(sc['msq_ids'],'msq first-10 x3',True); counts(sc['l1_ids'],'class L1',False)
