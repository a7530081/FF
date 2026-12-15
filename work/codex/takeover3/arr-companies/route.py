"""Rebuild three isolated company rescue trials. No playable registry changes."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
QUESTS = ROOT/'data/original-client/quests'
# QB, issuer (212), personnel, crew, approach range, prompt candidate, report
BRANCHES = {
    66216: (46,(1004884,4148860,212),(1002394,3975025,132),(1004886,4126725,152),4126642,6,19),
    66217: (48,(1004885,4148862,212),(1002388,4058244,128),(1004888,4126875,135),4126868,6,20),
    66218: (47,(1004883,4148861,212),(1002391,3643460,130),(1004887,4126792,140),4126799,13,18),
}
ALLIES = {
    46: [(4103768,1017,1001),(4103769,1018,1176),(4103770,1019,999)],
    47: [(4105366,1024,994),(4105365,1025,1006),(4105364,1026,1005)],
    48: [(4105799,1030,1003),(4105800,1031,1002),(4105801,1032,1004)],
}


def require(ok, label):
    if not ok:
        raise ValueError('company trials: '+label)


def read(name):
    return json.loads((QUESTS/name).read_bytes())


def battle(source, qid):
    qb,_,_,(crew,site,area),_,prompt,_ = BRANCHES[qid]
    b, = [x for x in source['battles'] if x['questId']==qid]
    require((b['questBattleId'],b['hostTerritoryId'],b['territoryTypeId'],b['cfc'],b['levelSync'],
             b['promptSeq'],b['battleSeq'])==(qb,area,qb+231,qb+294,24,2,2), 'battle identity')
    actor, = b['promptActors']
    require((actor['kind'],actor['id'])==('npc',crew) and b['promptCandidates']==[5,prompt], 'crew prompt')
    actor['levelRow'] = site
    raw = read(f'../quest-battles/{qb}.json')
    encounter = read(f'../encounters/e28-arr-qb/qb-{qb}.json')
    require(raw['questBattleId']==encounter['x_encounter']['questBattleId']==qb and raw['resultSequence']==2,
            'result listener')
    enemies = b['enemies']
    groups = raw['enemies']['waveGroups']
    waves = [groups['group-'+k] for k in 'TLAM']
    require(list(map(len,waves))==[2,2,4,1] and [p for w in waves for p in w]==[e['param'] for e in enemies]
            and len({e['levelRow'] for e in enemies})==9 and all(e['status']=='bound' for e in enemies),
            'nine enemies in file waves')
    allies = []
    for (level,base,name_id),role in zip(ALLIES[qb],('tank','healer','damage'),strict=True):
        pos, = [p for p in raw['allies']['layout'] if p['levelRow']==level]
        a, = [x for x in encounter['separate']['allies'] if x['levelRow']==level]
        candidate = pos['nameCandidate']
        require((pos['levelType'],pos['territoryTypeId'],pos['bnpcBaseId'])==(9,b['territoryTypeId'],base)
                and (a['role'],a['status'],a['bnpcBaseId'],a['bnpcNameId'])==('ally','bound',base,name_id)
                and (candidate['bnpcNameId'],candidate['displayNameTC'])==(name_id,a['name'])
                and candidate['sapphireNameMatchesTcSheet'] and pos['position']==a['position']
                and pos['param']==a['param'], 'ally '+str(level))
        allies.append(dict(param=pos['param'],levelRow=level,bnpcBaseId=base,position=pos['position'],yaw=pos['yaw'],
                           bnpcNameId=name_id,name=a['name'],wave=1,role=role,nameplateCheck='OPEN',
                           evidenceTier=candidate['tier'],encounterStatus=a['status']))
    b.update(promptScene=prompt,requestKind=10,resultSequence=255,scriptAllies=allies,scriptWaves=waves,
             sequenceBasis='Result listener on seq 2, victory advances to 255. Prompt and request kind INFERRED.',
             allyBasis='Layout name candidates REFERENCE, encounter bound, nameplates OPEN. Roles and arrival adapted.',
             waveBasis='Adapted file waves from enemies.waveGroups. Original timing OPEN.')
    b['sources'].append(f'data/original-client/encounters/e28-arr-qb/qb-{qb}.json separate.allies')
    return dict(source,battles=[b],generatedBy='work/codex/takeover3/arr-companies/route.py from qb-company-trial.json',
                switch='Opt-in company rescue trial only. Scene 5 versus crew prompt and nameplates OPEN.')


def route(q, ranges):
    qid = q['questId']
    qb,issuer,officer,crew,trigger,prompt,report = BRANCHES[qid]
    doc = read(f'scenes/{qid}.json')
    sheet = read(f'../../story/msq/quests/{qid}.json')
    script = read(f'../../story/scenes/{qid}.json')
    defs = script['defines']
    scenes = {s['scene']:s['steps'] for s in script['scenes']}
    locks = sorted(set(BRANCHES)-{qid})
    require(doc['questId']==sheet['id']==script['questId']==qid and q['level']==20
            and q['requirements']['previous']==[66047] and sorted(sheet['requirements']['questLock'])==locks,
            'identity and locks')
    require([(s['seq'],s['type']) for s in q['steps']]==[(0,'accept'),(1,'talk'),(2,'talk'),(255,'report')],
            'source steps')
    require(defs['QUESTBATTLE0']['value']==qb==q['questBattles'][0]['questBattleId'] and
            defs['ACTOR4']['value']==crew[0] and defs['EVENTRANGE0']['value']==trigger, 'battle defines')
    require(scenes[5]==scenes[prompt] and scenes[prompt][0]['method']=='YesNoQuestBattle'
            and scenes[prompt][0]['args']==[dict(define='QUESTBATTLE0')], 'duplicate confirmation handlers')
    require(any(s['method']=='return' and s.get('condition')=='ret#6 == true and ret#10' and s['args']==[1]
                for s in scenes[0]) and any(s['method']=='QuestReward' for s in scenes[report]), 'offer or report')
    radius, = [r for r in ranges if r['questId']==qid and r['levelRow']==trigger]
    require((radius['seq'],radius['territory'],radius['counter'],radius['threshold'],radius['serverEffect'])
            ==(2,crew[2],'UI8BH',1,'set-counter') and trigger!=crew[1], 'approach gate')
    q.update(sceneMapFile=f'trial/scenes/{qid}.json',gates=['Crew prompt order and timing OPEN'],
             trial=dict(switch='OF_QUEST_TRIAL',source='MSQ objectives, NPC layouts, range triggers, static scene handlers',
                        questLock=locks,rangeTrigger={k:radius[k] for k in ('territory','levelRow','centre','levelRadius','counter','threshold')},
                        unverified=['scene 5 versus crew prompt','range timing and retry','battle return and nameplates']))
    parts = {s['scene']:s for it in doc['interactions'] for s in it['scenes']}
    selected = []
    sites = {0:(issuer,0),1:(officer,1),2:(crew,prompt),255:(officer,report)}
    for step in q['steps']:
        seq = step['seq']
        (npc,site,area),n = sites[seq]
        ref, = step['targetEnpc']
        row = sheet['issuer']['placement'] if not seq else next(
            t['levelDetails'][0] for t in sheet['objectives']['todos'] if t['completesSeq']==seq)
        node, = [r for r in read(f'../npcs/{area}.json')['npcs'] if r['instanceId']==site]
        require((row['object'],row['levelId'],row['territoryId'])==(npc,site,area)==
                (ref['enpcBaseId'],ref['levelRow'],ref['territoryId']) and node['enpcBaseId']==npc and
                all(abs(a-b)<.001 for a,b in zip(node['position'],ref['position'],strict=True)), 'NPC '+str(site))
        part = parts[n]
        if seq==2:
            # The mapped actor in 66218 is an optional officer. Use the actual objective actor for all three.
            actor, = [it['actor'] for it in doc['interactions']+doc['noScene'] if it['sequence']==2 and it['actor']['id']==npc]
            start = part['startsQuestBattle']
            require(start['questBattleId']==qb and actor['define']=='ACTOR4', 'crew battle')
            step.update(type='quest-battle',questBattleId=qb)
            shared = dict(trigger='talk',headScene=n,confidence='inferred-objective',
                          playPlan=[dict(scene=n,playAfter=None,when=None)],hasCutscene=False,handsOverItems=False,
                          tradeItems=[],startsQuestBattle=start,completesStep=False)
            rule = dict(shared,actorId=npc,actorName=ref['name'])
            it = dict(shared,sequence=2,actor=actor,stepType='quest-battle',scenes=[part],needsFadeOrZoneMove=True,
                      nextSequenceOnComplete=None,alignCost=None,label='INFERRED, live OPEN',
                      basis=['ACTOR4 at ToDo Level after EVENTRANGE0. Only battle victory advances.'])
        else:
            it, = [x for x in doc['interactions'] if x['sequence']==seq and x['actor']['id']==npc]
            rule, = [r for r in step['interactions'] if r['actorId']==npc]
        require(defs[it['actor']['define']]['value']==npc and it['headScene']==rule['headScene']==n
                and it['playPlan']==rule['playPlan'] and [p['scene'] for p in it['playPlan']]==[n]
                and it['completesStep']==rule['completesStep']==(seq!=2), 'dispatch')
        it['placement'] = rule['placement'] = dict(territoryId=area,levelRow=site)
        step.update(interactions=[rule],scenes=[{k:part[k] for k in ('scene','offer','accepted','reward','completed')}])
        selected.append(it)
    used = {it['headScene'] for it in selected}
    doc.update(interactions=selected,noScene=[],unusedScenes=[dict(scene=n,role='outside trial') for n in sorted(scenes.keys()-used)],
               alignCost=None,override='Trial only. Scene 5 identical to second battle prompt, trigger OPEN.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True,stepsWithoutMapping=[],stepsWithOrderDpOnly=[])
    return doc


def build():
    source = json.loads((Path(__file__).resolve().parents[1]/'arr-city-rules/qb-company-trial.json').read_bytes())
    ranges = read('range-triggers.json')['rows']
    rows = [q for q in read('definitions-e25d.json')['quests'] if q['questId'] in BRANCHES]
    require(sorted(q['questId'] for q in rows)==sorted(BRANCHES), 'three branches')
    outputs = {}
    for q in rows:
        qid = q['questId']
        qb = BRANCHES[qid][0]
        outputs[f'trial/scenes/{qid}.json'] = route(q,ranges)
        outputs[f'trial/{qid}.json'] = q
        outputs[f'../quest-battles/instance-qb{qb}.json'] = battle(source,qid)
    return outputs


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    check = parser.parse_args().check
    for name,obj in build().items():
        path = QUESTS/name
        text = json.dumps(obj,ensure_ascii=False,indent=1)+'\n'
        if check:
            require(path.read_text(encoding='utf-8')==text,'stale '+name)
        else:
            path.write_bytes(text.encode())
    print('PASS 66216/17/18: exclusive branches, range before crew, QB46/48/47 x9 enemies +3 allies, prompts 6/6/13 inferred')
