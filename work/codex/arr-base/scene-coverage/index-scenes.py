"""Task 23 B6: map score and trace candidates. Read-only inputs; no client/server entry point."""
import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys

OUT = Path(__file__).resolve().parent
ARR = OUT.parent
REPO = ARR.parents[2]
R10 = Path('D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10')
PACK = REPO/'work/world-evidence-pack/v2/research_completion/rewards_scripts/normalized'
RANK = {'structure':4,'join':3,'reference':2,'order-exact':2,'order-dp':1}

def doc(path):
    return json.loads(path.read_bytes())

def save(name, value):
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf8',newline='\n')

def key_signature(scene, ignored):
    steps=[{k:v for k,v in s.items() if k not in ignored} for s in scene['steps']]
    return hashlib.sha256(json.dumps(steps,ensure_ascii=False,sort_keys=True).encode()).hexdigest()

def hints(wanted):
    vm=defaultdict(dict)
    for path in sorted((R10/'modules/quest_dispatch/data').glob('all_scene_vm_[0-3].jsonl.gz')):
        with gzip.open(path,'rt',encoding='utf8') as stream:
            for line in stream:
                r=json.loads(line)
                if r['quest_id'] not in wanted: continue
                v=r['original_VM']; summary=vm[r['quest_id']].setdefault(r['scene_id'],[0,None,None,0])
                summary[0]+=1
                if v.get('error'): summary[3]+=1; continue
                n=v['engine_call_count']
                summary[1]=n if summary[1] is None else min(summary[1],n)
                summary[2]=n if summary[2] is None else max(summary[2],n)
    routes=defaultdict(lambda:defaultdict(list))
    with gzip.open(R10/'modules/quest_execution/data/quest_progress_execution.jsonl.gz','rt',encoding='utf8') as f:
        for line in f:
            r=json.loads(line); q=r['quest_id']
            if q not in wanted: continue
            for s in r.get('steps',[]):
                actor=None; keys=[]; flags=[]
                for c in s.get('remaining_consumers') or []:
                    actor=(c.get('known_step_fields') or {}).get('DataId') or c.get('actor_id') or actor
                    if c.get('field')=='CompletionQuestVariablesFlags': flags.append(c.get('value'))
                    if c.get('field')=='DialogueChoices':
                        keys.extend(x['Prompt'] for x in c.get('value') or [] if x.get('Prompt') and not x.get('ExcelSheet'))
                if actor is not None: routes[q][s.get('sequence'),actor].append([keys,flags])
    return vm,routes

def main():
    cli=argparse.ArgumentParser(description=__doc__); cli.add_argument('checkout',type=Path);args=cli.parse_args()
    root=args.checkout.resolve(); assert root.is_relative_to(ARR) and (root/'.git').is_dir()
    graph=doc(ARR/'roadmap.json'); scope={q['id']:q for q in graph['input_graph'] if 'scene-order' in q['missing']}
    assert len(scope)==208
    stages=defaultdict(list)
    for city,stations in graph['route_stations'].items():
        for i,s in enumerate(stations,1):
            for q in s['quests']: stages[q].append([city,i,s['orderKey'],s['key']])
    vm,routes=hints(scope)
    sys.path.insert(0,str(REPO/'work/lane-scenes'))
    import sapphire_ref
    methods=sapphire_ref.load_methods()
    constants={int(x['quest_id']):x.get('constants_and_enum_values') or {} for line in (PACK/'sapphire_quest_scripts_all.jsonl').open(encoding='utf8') if (x:=json.loads(line))}
    records=doc(REPO/'work/quest-data/cache/records.json')
    live={(r['questId'],s['sequence'],s['actorId'],s['headScene']) for r in doc(REPO/'work/e25c/out/live-scene-list.json')['list'] for s in r['measure']}
    quests=[]; field_jobs=[]; classes=Counter(); historical=Counter()
    for q,g in sorted(scope.items()):
        mp=doc(root/f'data/original-client/quests/scenes/{q}.json')
        source=doc(root/f'data/story/scenes/{q}.json')
        scenes={s['scene']:s for s in source['scenes']}
        empty={n:all(v.get('kind') in ('return','wait') for v in s['steps']) for n,s in scenes.items()}
        full={n:key_signature(s,{'i'}) for n,s in scenes.items()}
        old={n:key_signature(s,{'i','id','text','texts','speaker','speakerBasis'}) for n,s in scenes.items()}
        keys=defaultdict(set); ref=defaultdict(set)
        for n,s in scenes.items():
            for step in s['steps']:
                for k in [step.get('textKey'),*(step.get('textKeys') or [])]:
                    if isinstance(k,str) and k: keys[k].add(n)
        by=methods.get(q) or methods.get(str(q))
        if by:
            low={k.lower():v for k,v in records[str(q)]['defines'].items()}; cv={k.lower():v for k,v in constants.get(q,{}).items()}
            for t in sapphire_ref.parse_quest(by)[0]:
                a=(t.get('actor') or '').lower(); aid=cv.get(a) if isinstance(cv.get(a),int) else low.get(a)
                if isinstance(aid,int):ref[aid,t['seq']].add(t['scene'])
        anchors=sorted({s['scene'] for it in mp['interactions'] if RANK.get(it['confidence'],0)>=2 for s in it['scenes']})
        rows=[]
        for i,it in enumerate(mp['interactions']):
            seq=it['sequence'];actor=it['actor']['id'];head=it['headScene']; conf=it['confidence'];chain=[s['scene'] for s in it['scenes']]
            sap=sorted(ref[actor,seq]|ref[actor,None]); r=routes[q][seq,actor]
            prompts={k:sorted(keys[k]) for ks,_ in r for k in ks}
            flags=[v for _,ff in r for v in ff]
            lo=max((x for x in anchors if x<head),default=-1);hi=min((x for x in anchors if x>head),default=max(scenes,default=-1)+1)
            window=[n for n in sorted(scenes) if lo<n<hi]; dp=conf=='order-dp'
            twins=[j for j,jt in enumerate(mp['interactions']) if j!=i and jt['confidence']=='order-dp' and jt['sequence']==seq and old.get(jt['headScene'])==old.get(head)] if dp else []
            def behavior(interaction):
                heads=[s['scene'] for s in interaction['scenes']]
                return [(full.get(n),p.get('when'),heads.index(p['playAfter']) if p.get('playAfter') in heads else p.get('playAfter'))
                        for n,p in zip(heads,interaction['playPlan'],strict=True)]
            exact=[j for j in twins if behavior(mp['interactions'][j])==behavior(it)]
            assigned_empty=all(empty.get(n,False) for n in chain)
            strict=assigned_empty and all(empty.get(n,False) for n in sap+window)
            cls='anchor' if not dp else ('E' if strict else 'e-fail' if assigned_empty else 'D' if twins else 'U')
            candidates={head,*sap,*[n for ns in prompts.values() for n in ns],*[mp['interactions'][j]['headScene'] for j in twins]}
            unique_keys={ns[0] for ns in prompts.values() if len(ns)==1}
            conflicting=bool((set(sap)|unique_keys)-{head})
            observed_vm=all((z:=vm[q].get(n)) and z[1]==z[2]==z[3]==0 for n in set(chain+sap+window))
            # Equality concerns visible and returned behavior on this same local build. Never infer server selection.
            vm_class=cls=='E' and observed_vm
            critical=dp and (it['completesStep'] or (q,seq,actor,head) in live)
            row=dict(index=i,seq=seq,actor=actor,listener=it['actor'].get('listenerRow'),define=it['actor'].get('define'),trigger=it['trigger'],
                     completes=it['completesStep'],next=it.get('nextSequenceOnComplete'),head=head,chain=chain,confidence=conf,basis=it['basis'],
                     candidates=sorted(candidates),sapphire=sap,prompts=prompts,flags=flags,R10class=cls,
                     anchorWindow=[lo,hi],sameSignature=twins,identicalChain=exact,vmConfirmsEmptyWindow=vm_class,
                     conflict=conflicting,historicalRequired=(q,seq,actor,head) in live,needsSequenceTrace=critical,
                     conditions=it['actor'].get('condition'),storedPlan=it['playPlan'],
                     observedPlan=None)
            rows.append(row);classes[cls]+=1
            if row['historicalRequired']:historical[cls]+=1
        unassigned=[]
        for i,s in enumerate(mp.get('noScene',[])):
            seq=s['sequence']; actor=s['actor']['id']
            sap=sorted(ref[actor,seq]|ref[actor,None]); matched=routes[q][seq,actor]
            prompts={k:sorted(keys[k]) for ks,_ in matched for k in ks}
            unassigned.append(dict(**s,index=i,sapphire=sap,prompts=prompts,
                                   candidates=sorted(set(sap)|{n for ids in prompts.values() for n in ids}),
                                   conditions=it['actor'].get('condition'),storedPlan=it['playPlan'],
                     observedPlan=None))
        quest=dict(quest=q,name=g['name'],kind=g['kind'],otherGaps=[v for v in g['missing'] if v!='scene-order'],
                   stations=stages[q],rows=rows,noScene=unassigned,unused=mp.get('unusedScenes',[]),
                   luaScenes=sorted(scenes),vm=vm[q],override=mp.get('override'))
        quests.append(quest)
        for row in rows:
            if row['needsSequenceTrace'] or (row['confidence']=='order-dp' and row['conflict']):
                field_jobs.append([q,row['index']])
    save('interactions.json',quests)
    byq={q['quest']:q for q in quests}
    def priority(pair):
        q,i=pair;item=byq[q];r=item['rows'][i]
        gate_count=sum(x['needsSequenceTrace'] for x in item['rows'])
        return (min((s[1] for s in item['stations']),default=10**5),bool(item['otherGaps']),gate_count,
                not (r['conflict'] or r['R10class']=='e-fail'),q,r['seq'],i)
    field_jobs.sort(key=priority)
    save('measurement.json',field_jobs)
    scheduling=[]
    for quest in quests:
        q=quest['quest'];rows=quest['rows']
        required=[r for r in rows if r['needsSequenceTrace']]
        old_required=[r for r in rows if r['historicalRequired']]
        # Each residual explicit dispatch decision must be captured; count no shared state between different quests.
        hard=[r for r in required if not (r['R10class']=='E' and r['vmConfirmsEmptyWindow'])]
        equiv=[r for r in required if r not in hard]
        visual_only=[r['index'] for r in equiv]
        scheduling.append(dict(quest=q,stations=quest['stations'],otherGaps=quest['otherGaps'],
                               measure=[r['index'] for r in hard],sameEmptyWindow=visual_only,
                               exactServerIds=[r['index'] for r in required],
                               historicalCount=len(old_required),remainingVisualChecks=len(hard),
                               first=next((r['index'] for r in hard if r['conflict'] or r['R10class']=='e-fail'),
                                          hard[0]['index'] if hard else visual_only[0] if visual_only else None)))
    scheduling.sort(key=lambda r:(min((s[1] for s in r['stations']),default=10**5),bool(r['otherGaps']),r['remainingVisualChecks'],r['quest']))
    save('schedule.json',scheduling)

    save('counts.json',dict(checkout=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD']).decode().strip(),quests=len(quests),
         interactions=sum(len(x['rows']) for x in quests),noScene=sum(len(x['noScene']) for x in quests),classes=classes,
         historicalWithinScope=historical,fieldInteractions=len(field_jobs),fieldQuests=len({x[0] for x in field_jobs}),
         noCritical=[q['quest'] for q in quests if not any(x['needsSequenceTrace'] for x in q['rows'])]))
if __name__=='__main__':
    main()
