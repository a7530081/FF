"""Regenerate the isolated 66260/QB57 trial and verify the existing 66261 handoff."""
import argparse
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
QUESTS=HERE.parents[3]/'data/original-client/quests'


def read(rel):
    return json.loads((QUESTS/rel).read_bytes())


def require(ok,label):
    if not ok:
        raise ValueError('Claxio: '+label)


def battle():
    source=json.loads((HERE.parent/'arr-city-rules/qb57-trial.json').read_bytes())
    b,=source['battles']
    require((b['questId'],b['questBattleId'],b['cfc'],b['hostTerritoryId'],b['territoryTypeId'],b['levelSync'],
             b['timeLimitMin'],b['promptSeq'],b['battleSeq'],b['promptScene'],b['waive'])==
            (66260,57,350,152,303,26,30,3,3,4,False),'battle')
    actor,=b['promptActors']
    require((actor['kind'],actor['id'])==('npc',1002998),'prompt actor')
    actor['levelRow']=3853930
    raw=read('../quest-battles/57.json')
    encounter=read('../encounters/e28-arr-qb/qb-57.json')
    require(raw['questBattleId']==encounter['x_encounter']['questBattleId']==57 and raw['resultSequence'] is None,
            'review result listener')
    waves=[raw['enemies']['waveGroups'][k] for k in ('1','2','3','boss')]
    require(list(map(len,waves))==[3,5,2,1] and sorted(p for w in waves for p in w)==
            sorted(e['param'] for e in b['enemies']) and len({e['levelRow'] for e in b['enemies']})==11,'enemy waves')
    unresolved,=encounter['separate']['unboundEnemies']
    require(unresolved['levelRow']==4261155 and unresolved['bnpcBaseId']==1584,'disputed row')
    for e in b['enemies']:
        src,=[p for p in raw['enemies']['layout'] if p['levelRow']==e['levelRow']]
        require((src['levelType'],src['territoryTypeId'])==(9,303) and
                all(src[k]==e[k] for k in ('param','bnpcBaseId','position','yaw','wave')),'placement '+e['param'])
        name=src['nameCandidate']
        if e['levelRow']==4261155:
            siblings=[n['bnpcNameId'] for n in b['enemies'] if n['bnpcBaseId']==1584 and n['levelRow']!=4261155]
            require(siblings==[69,69,69] and e['bnpcNameId'] is None and e['status']=='candidate' and
                    e['candidate']['bnpcNameId']==69 and name['bnpcNameId']==68==e['alternatives'][0]['bnpcNameId'],
                    'preserve unresolved 68 versus 69')
        else:
            require(e['status']=='bound' and e['bnpcNameId']==e['candidate']['bnpcNameId']==name['bnpcNameId'] and
                    e['candidate']['name']==name['displayNameTC'],'existing enemy '+e['param'])
    allies=[]
    for level,base,nid,role in [(4255892,1586,619,'tank'),(4255894,1587,620,'healer')]:
        p,=[x for x in raw['allies']['layout'] if x['levelRow']==level]
        a,=[x for x in encounter['separate']['allies'] if x['levelRow']==level]
        name=p['nameCandidate']
        require((p['territoryTypeId'],p['levelType'],p['bnpcBaseId'])==(303,9,base) and
                (a['status'],a['role'],a['bnpcBaseId'],a['bnpcNameId'])==('bound','ally',base,nid) and
                a['param']==p['param'] and a['position']==p['position'] and
                (name['bnpcNameId'],name['displayNameTC'])==(nid,a['name']) and name['sapphireNameMatchesTcSheet'],'ally')
        allies.append(dict(param=p['param'],levelRow=level,bnpcBaseId=base,bnpcNameId=nid,name=a['name'],
                           position=p['position'],yaw=p['yaw'],wave=1,role=role,nameplateCheck='OPEN',
                           evidenceTier=name['tier'],encounterStatus=a['status']))
    b.update(waive=True,promptTargets=dict(npcs=[1002998],eobjs=[]),requestKind=10,resultSequence=255,
             scriptAllies=allies,scriptWaves=waves,
             sequenceBasis='INFERRED: prompt at sequence 3. No result listener in 57.json. Only victory advances to report.',
             allyBasis='Adapted roles and arrival. Unbound ENpc 4256371 excluded.',
             waveBasis='Adapted groups 1,2,3,boss. Original timing and victory condition OPEN.')
    b['sources'].append('data/original-client/encounters/e28-arr-qb/qb-57.json')
    return dict(source,generatedBy='work/codex/takeover3/arr-claxio/route.py from qb57-trial.json',
                switch='Trial only. OF_QB57=1 plus OF_QB57_NAMES=candidate required. Level 4261155 remains unbound.')


def check_npc(step,zone,actor,site):
    npc,=step['targetEnpc']
    require((npc['territoryId'],npc['enpcBaseId'],npc['levelRow'])==(zone,actor,site),'NPC site')
    placed,=[p for p in read(f'../npcs/{zone}.json')['npcs'] if p['instanceId']==site and p['enpcBaseId']==actor]
    require(max(abs(x-y) for x,y in zip(npc['position'],placed['position']))<.01,'NPC origin')


def handoff():
    q,=[r for r in read('playable.json')['quests'] if r['questId']==66261]
    doc=read('scenes/66261.json')
    require(q['requirements']['previous']==[66260] and q['level']==22 and q['rewards']['gil']==1140,'66261 gate')
    for seq,zone,actor,site,chain in [(0,152,1000580,1146516,[0,1]),(1,132,1000168,1141151,[2]),
                                      (2,148,1000734,1317444,[3]),(255,153,1000590,1146551,[4])]:
        step,=[s for s in q['steps'] if s['seq']==seq]
        check_npc(step,zone,actor,site)
        it,=[r for r in doc['interactions'] if r['sequence']==seq and r['actor']['id']==actor]
        require([s['scene'] for s in it['scenes']]==chain==[s['scene'] for s in it['playPlan']],'66261 scene')


def build():
    handoff()
    q=read('e27-gap-data-2/66260.json')['definition']
    doc=read('scenes/66260.json')
    sheet=read('../../story/msq/quests/66260.json')
    script=read('../../story/scenes/66260.json')
    require(q['questId']==doc['questId']==script['questId']==sheet['id']==66260 and
            q['nativeId']==doc['nativeId']==script['nativeId']==sheet['nativeId'] and q['requirements']['previous']==[66255]
            and q['level']==22 and q['rewards']['gil']==1624 and not q['rewards']['optionalItems'],'identity')
    require([script['defines'][k]['value'] for k in ('ACTOR0','ACTOR1','ACTOR2','SEQ_0_ACTOR0_LQ','QUESTBATTLE0')]
            ==[1000580,1002937,1002998,90,57],'script')
    scenes={s['scene']:s['steps'] for s in script['scenes']}
    require(any(s['method']=='QuestAccepted' for s in scenes[90]) and
            any(s['method']=='YesNoQuestBattle' and s['args']==[dict(define='QUESTBATTLE0')] for s in scenes[4]) and
            any(s['method']=='QuestReward' for s in scenes[11]),'scene functions')
    listeners=next(x for x in sheet['objectives']['sequences'] if x['seq']==3)['listeners']
    require([l['id'] for l in listeners if l['kind']=='ENpcResident']==[1002998] and
            all(l['role']=='present' for l in listeners if l['kind']=='EObj'),'only one NPC')
    circle,=sheet['objectives']['todos'][2]['levelDetails']
    require((circle['levelId'],circle['levelType'])==(4309068,51),'search area')
    originals={it['sequence']:it for it in doc['interactions'] if it['sequence']!=3}
    parts={s['scene']:s for it in doc['interactions'] for s in it['scenes']}
    require(parts[4]['startsQuestBattle']['questBattleId']==57 and parts[90]['accepted'],'prompt and accept')
    actor,=[row['actor'] for row in doc['noScene'] if row['sequence']==3 and row['actor']['id']==1002998]
    actor.update(listenerRow=2,condition=[0,0])
    doc['interactions']=[]
    for seq,npc,site,chain in [(0,1000580,1146516,[0,90]),(1,1002937,3775547,[2]),(2,1000580,1146516,[3]),
                               (3,1002998,3853930,[4]),(255,1000580,1146516,[11])]:
        step,=[s for s in q['steps'] if s['seq']==seq]
        check_npc(step,152,npc,site)
        rule,=[r for r in step['interactions'] if r['actorId']==npc]
        require([s['scene'] for s in rule['playPlan']]==chain,'corrected route')
        if seq==3:
            require(rule['startsQuestBattle']['questBattleId']==57,'quest battle')
            rule.update(completesStep=False,confidence='inferred-listener')
            step.update(type='quest-battle',questBattleId=57,interactions=[rule],targetEobj=[])
            it=dict(sequence=3,actor=actor,stepType='quest-battle',trigger='talk',nextSequenceOnComplete=None,
                    handsOverItems=False,tradeItems=[],hasCutscene=False,basis=rule['e27Basis'],alignCost=None,
                    label='INFERRED: ACTOR2 on seq 3. No speaker on the prompt. Only victory advances.')
        else:
            it=originals[seq]
            require(it['actor']['id']==npc,'NPC interaction')
            if seq==2:
                it['basis']=['Scene 3 speaker KOMUXIO. Scene 4 attributed to the following objective.']
        rule['placement']=dict(territoryId=152,levelRow=site)
        it.update(scenes=[parts[n] for n in chain],needsFadeOrZoneMove=any(parts[n]['fadeOutWithoutFadeIn'] for n in chain))
        for key in ('headScene','playPlan','startsQuestBattle','completesStep','placement','confidence'):
            it[key]=rule[key]
        doc['interactions'].append(it)
    q.update(sceneMapFile='trial/scenes/66260.json',gates=[],trial=dict(switch='OF_QUEST_TRIAL',
             source='e27-gap-data-2, TC listeners, zone 152 layout and decoded scenes',
             unverified=['Prompt actor and entry timing','Level 4261155 name 68 or 69','Battle return and camera fades']))
    doc.update(noScene=[],alignCost=None,unusedScenes=[dict(scene=n,role='empty-handler') for n in range(5,11)],
               override='Trial only. Prompt belongs to the sequence 3 actor by inference. Scene 90 follows the offer.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True,stepsWithOrderDpOnly=[],stepsWithoutMapping=[])
    return {'trial/66260.json':q,'trial/scenes/66260.json':doc,'../quest-battles/instance-qb57.json':battle()}

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    check=parser.parse_args().check
    for name,value in build().items():
        path=QUESTS/name
        text=json.dumps(value,ensure_ascii=False,indent=1)+'\n'
        if check:
            require(path.read_text(encoding='utf8')==text,'stale '+name)
        else:
            path.write_bytes(text.encode())
    print('PASS 66260 + 66261: corrected prompt, 4 waves, 2 allies, Level 4261155 remains OPEN')
