"""B8: join the 183 class and 40 other quests to sheet-derived memberships, real unlocks, aliases, and prior conditions."""
from collections import Counter,defaultdict
import json
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ARR=HERE.parent
def read(p):
    return json.loads(p.read_bytes())
def save(name,value):
    (HERE/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
root=Path(sys.argv[1]).resolve()
assert root.is_relative_to(ARR) and (root/'.git').is_dir()
dir=root/'data/original-client/quests'
graph={q['id']:q for q in read(ARR/'roadmap.json')['input_graph']}
status={q['id']:q for q in read(ARR/'quest-status.json')}
listed=read(dir/'playable.json')
play={q['questId']:q for q in listed['quests']}
defs={q['questId']:q for q in read(dir/'definitions-e25d.json')['quests']}
aliases=listed['aliases']
guild={v['questId']:{'abbr':k,**v} for k,v in read(dir/'guild-join-results.json')['classes'].items()}
records={}; memberships=defaultdict(list);family={}
for f in sorted(dir.glob('class-*.json')):
    sheet=read(f); group=f.stem.removeprefix('class-');family[group]=sheet
    for i,o in enumerate(sheet['order']):
        memberships[o['questId']].append(dict(group=group,index=i,role=o['role'],phase=o['phase'],abbr=o['abbr']))
    for q in sheet['quests']:
        records[q['questId']]=(f.name,q)
unlock=read(dir/'unlocks.json')
for q in unlock['quests']:
    records.setdefault(q['questId'],('unlocks.json',q))
rows=[];starts=defaultdict(list);jobs=defaultdict(list)
for id,g in sorted(graph.items()):
    if g['kind'] not in ('class','other'):continue
    s=status[id];name,q=records[id];req=q['requirements']
    previous=[r['id'] for r in req['previousQuests']]
    assert set(previous)==set(s['prerequisites']) and req['previousQuestJoin']==s['join'],(id,previous,s['prerequisites'])
    prereqs=[]
    for n in previous:
        a=aliases.get(str(n),[])
        prereqs.append(dict(id=n,kind=graph[n]['kind'] if n in graph else 'outside521',
                            listed=n in play,listedAliases=[v for v in a if v in play],status=status.get(n,{}).get('status')))
    jobrewards=[{k:v for k,v in j.items() if k in ('abbr','phase','order','unlocksJob','soulCrystal','jobCertificate','unlockActions','unlockTraits')}
                for j in q.get('jobQuest',[])]
    issues=[]
    if id not in play:issues.append('not-listed')
    if s['blockedCapabilities']:issues.append('unserved-capabilities')
    if prereqs and not (any if s['join']=='any' else all)(v['listed'] or v['listedAliases'] for v in prereqs):issues.append('unlisted-prerequisite')
    r=dict(id=id,name=q['name'],kind=g['kind'],level=q['level'],source=name,groups=g['groups'],roles=q['memberships'],
           chain=memberships[id],requirements={k:req.get(k) for k in ['classJobCategory','classJobCategory1','classJobRequiredId','startClassVariant','grandCompany','grandCompanyRank','questLock','acceptChecks']},
           previous=prereqs,join=s['join'],aliases=aliases.get(str(id),[]),guild=guild.get(id),jobRewards=jobrewards,
           status=s['status'],statusReason=s['reason'],modelGaps=g['missing'],blockedCapabilities=s['blockedCapabilities'],
           currentDefinition=id in defs,currentGates=(defs.get(id) or {}).get('gates',[]),installed=id in play,issues=issues,
           issuer=q['issuer'],receiver=q['receiver'],unlockParams=q.get('unlockParams',[]))
    if id in defs:
        derived=defs[id]['requirements']
        r['definitionPrerequisites']=derived
        r['prerequisiteDisagreement']=set(derived['previous'])!=set(previous) or derived['previousJoin']!=s['join']
    for repo in r['chain']:
        group=repo['group']
        if repo['role']=='guild-join-prerequisite' or req.get('startClassVariant') or (repo['index']==0):
            starts[group].append(id)
    for j in jobrewards:
        if j.get('unlocksJob'): jobs[j['unlocksJob']].append(dict(quest=id,group=g['groups'],previous=previous,join=s['join'],
            category=req['classJobCategory'],level=q['level'],soulCrystal=j['soulCrystal'],certificate=j['jobCertificate'],status=s['status']))
    rows.append(r)
assert Counter(q['kind'] for q in rows)=={'class':183,'other':40}
groups={}
for name in sorted({v for r in rows for v in r['groups']}):
    match=[r for r in rows if name in r['groups']]
    groups[name]=dict(quests=[r['id'] for r in match],status=dict(Counter(r['status'] for r in match)),listed=sum(r['installed'] for r in match),
                      gaps=dict(Counter(v for r in match for v in r['modelGaps'])))
assert len(jobs)==10 and all(len(v)==1 for v in jobs.values()),jobs.keys()
story=Path(sys.argv[2]).resolve()
entry={}
for group,doc in family.items():
    group_rows=[r for r in rows if any(o['group']==group for o in r['chain'])]
    joinrow,=[r for r in group_rows if r['guild']]
    parent=group.split('-')[0]
    first=read(story/(parent+'.json'))['chain'][0]
    origin=next(r for r in group_rows if r['id']==first['id'])
    variants=[r for r in group_rows if r['id'] in first['alternatives']]
    openings=[origin,*variants]
    start=[r['id'] for r in openings if r['definitionPrerequisites'].get('startClassJobId')]
    after_join=[r['id'] for r in openings if joinrow['id'] in [p['id'] for p in r['previous']]]
    entry[group]=dict(guildQuest=joinrow['id'],guildIssuer=joinrow['guild']['issuerEnpcBaseId'],guildTerritory=joinrow['guild']['issuerTerritory'],
        openingTable='data/story/jobquests/'+parent+'.json#/chain/0',startClassEntry=start,afterGuild=after_join,first=origin['id'],startClass=origin['definitionPrerequisites'].get('startClassJobId'),
        firstPrevious=[p['id'] for p in origin['previous']], alternatives=[{'id':r['id'],'previous':[n['id'] for n in r['previous']],
                    'join':r['join'],'activeAlias':origin['id'] in r['aliases']} for r in variants])
story=Path(sys.argv[2]).resolve()
for abbr,items in jobs.items():
    j,=items
    raw=read(story/(abbr+'.json')); job=raw['classJob']
    chain,=[r for r in raw['chain'] if r['id']==j['quest']]
    if not (job['unlockQuestId']==j['quest'] and job['soulCrystalItemId']==j['soulCrystal']['itemId']
            and chain['previousQuestJoin']==j['join'] and [p['id'] for p in chain['previousQuests']]==j['previous']
            and chain['unlocks']['job']==abbr):raise ValueError(abbr)
    j['classJobRow']=job['id'];j['parentClass']=job['parent'];j['source']='data/story/jobquests/'+abbr+'.json'
for r in rows:
    if r['kind']=='other':
        assert sum(m['role'] in ('mount-unlock','instance-requires','instance-unlock') for m in r['roles'])==1
assert not any(r.get('prerequisiteDisagreement') for r in rows)
result=dict(entry=entry,checkout=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD']).decode().strip(),groups=groups,
    classEntryCandidates={k:sorted(set(v)) for k,v in starts.items()},jobUnlocks=jobs,total=len(rows),rows=rows)
save('quests.json',result)
print(len(rows),len(groups),len(jobs),sum(r['installed'] for r in rows))

