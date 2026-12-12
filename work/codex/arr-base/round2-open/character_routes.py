"""Solve the three-city lower bound against native prerequisite closure, original jobs and quest locks."""
import hashlib
import itertools
import json
from pathlib import Path


def solve(root,model,plans,aliases,definitions):
    targets={r['quest'] for r in plans}
    worlds=model['route_stations']
    graph={r['id']:r for r in model['input_graph']}
    lookup={}
    missing=set()
    fingerprints={}
    todo=list(targets)
    while todo:
        q=todo.pop()
        if q in lookup or q in missing:
            continue
        path=root/f'data/story/quests/quests/{q}.json'
        if not path.is_file():
            missing.add(q)
            continue
        raw=path.read_bytes()
        fingerprints[q]=hashlib.sha256(raw).hexdigest()
        rec=json.loads(raw)['requirements']
        modeled=definitions.get(q,{}).get('requirements',{})
        if modeled.get('classJobUnlock') and modeled.get('startClassJobId') is None:
            rec['guildOpens']=modeled['classJobUnlock']
            rec['startClassVariant']=None
        lookup[q]=rec
        todo.extend(x['id'] for x in rec['previousQuests'])
        todo.extend(aliases.get(q,[]))
    cities={'limsa':(3,26),'gridania':(4,5,6),'uldah':(1,2,7)}
    companies={1:66217,2:66216,3:66218}
    profiles={}
    for city,jobs in cities.items():
        possible={q for s in worlds[city] for q in s['quests']}
        for job,gc in itertools.product(jobs,companies):
            completed=set()
            order=[]
            def rank(q):
                # Take this character's own start variant before its guild-join alias.
                return (not bool(lookup[q].get('startClassVariant')),q)
            while True:
                before=len(completed)
                for q in sorted(lookup,key=rank):
                    if q in completed:
                        continue
                    r=lookup[q]
                    if q in graph and graph[q]['kind']=='main' and q not in possible:
                        continue
                    if q in companies.values() and q!=companies[gc]:
                        continue
                    if r.get('startClassVariant') and r['startClassVariant']['classJobId']!=job:
                        continue
                    group=r.get('grandCompany')
                    if group and (group.get('id') if isinstance(group,dict) else group)!=gc:
                        continue
                    if completed.intersection(r['questLock']) or completed.intersection(aliases.get(q,[])):
                        continue
                    prior=r['previousQuests']
                    met=[x['id'] in completed or bool(completed.intersection(aliases.get(x['id'],[]))) for x in prior]
                    if met and not (any(met) if r['previousQuestJoinMeaning']=='any' else all(met)):
                        continue
                    completed.add(q)
                    order.append(q)
                if len(completed)==before:
                    break
            profiles[city,job,gc]=order
    def coverage(combo):
        return targets.intersection(set().union(*(set(profiles[c]) for c in combo)))
    choices=[[k for k in profiles if k[0]==c] for c in cities]
    weights={q:sum(r['quest']==q for r in plans) for q in targets}
    def score(combo):
        return (len(coverage(combo)),sum(weights[q] for q in targets.intersection(profiles[combo[0]])))
    best=max(itertools.product(*choices),key=score)
    assigned=set()
    routes=[]
    for c in best:
        order=profiles[c]
        ids=[q for q in order if q in targets-assigned]
        observations=[r['selector'] for q in ids for r in plans if r['quest']==q]
        assigned.update(ids)
        routes.append(dict(city=c[0],originalJob=c[1],grandCompany=c[2],quests=ids,observations=observations,
                           count=len(observations),legalPrerequisiteCompletionOrder=order))
    return dict(routes=routes,uncovered=sorted(targets-assigned),missingSource=sorted(missing),
                examinedNativeRows=len(lookup),sourceFingerprint=hashlib.sha256(json.dumps(fingerprints,sort_keys=True).encode()).hexdigest(),
                guildUnlockOverrides={q:r['guildOpens'] for q,r in lookup.items() if r.get('guildOpens')},
                startingJobOfObserved={q:r['startClassVariant'] for q,r in lookup.items() if q in targets and r['startClassVariant']},
                conditions='Prerequisite order honors original job, character starting city, grand company, all/any, native quest locks and baseline alias exclusion. Assumes attainable levels, freely switchable unlocked jobs, reachable zones and completed engine work; no claim of live timing.')
