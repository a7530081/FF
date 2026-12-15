"""Offline west approach quest 70057. IC 5060 is separate from the later CFC 15 duty."""
import argparse
import json
from math import dist
from pathlib import Path

QUESTS=Path(__file__).resolve().parents[4]/'data/original-client/quests'


def read(path):
    return json.loads((QUESTS/path).read_bytes())


def require(ok,label):
    if not ok:
        raise ValueError('west: '+label)


def build():
    q=read('../../../work/codex/takeover3/arr-city-rules/70057-isolated.json')
    doc=read('scenes/70057.json')
    sheet=read('../../story/msq/quests/70057.json')
    lua=read('../../story/scenes/70057.json')
    qb=read('../quest-battles/5060.json')
    candidate=read('../duties/e27-2x-b/865.json')
    require(q['questId']==doc['questId']==sheet['id']==lua['questId']==qb['quest']['id']==70057 and
            q['level']==sheet['requirements']['classJobLevel']==49 and q['trial']['order']=='INFERRED','quest')
    require(q['requirements']['previous']==[r['id'] for r in sheet['requirements']['previousQuests']]==[66058] and
            read('trial/66058.json')['questId']==66058 and
            any(v['questId']==66573 and v['requirements']['previous']==[70057] for v in read('playable.json')['quests']),
            'handoff')
    for rewards in (q['rewards'],sheet['rewards']):
        require(rewards['gil']==3463 and not rewards['items'] and
                [(i['itemId'],i['count']) for i in rewards['optionalItems']]==[(3183,1),(3191,1),(27677,1),(5826,2)],
                'mandatory reward choice')
    duty=candidate['duty']
    require((candidate['cfc'],duty['instanceContentRow'],duty['territoryType'],duty['levelRequired'],
             duty['levelSync'],duty['party']['totalPlayers'],duty['timeLimitMin'])==(865,5060,1049,49,50,1,60) and
            not candidate['registered'],'single player instance content')
    require(qb['entry']['questSequence']==2 and qb['entry']['actor']['id']==1006713 and
            qb['entry']['scenes']==[6,7] and qb['entry']['confidence']=='order-dp' and qb['resultSequence']==4 and
            not qb['enemies']['layout'],'revisit obsolete prompt mapping or new combat evidence')
    defs=lua['defines']
    require([defs[k]['value'] for k in ('ACTOR0','ACTOR1','ACTOR2','EOBJECT0','QUESTBATTLE0','TERRITORYTYPE0',
            'TERRITORYTYPE1','REWARD_MOUNT_OPEN','QST_ACCEPT_CHECK_01')]==
            [1006690,1006578,1006633,2002252,5060,1049,140,17,66572],'script constants')
    for hook,terms in [('IsAcceptDirectorResult',['== SEQ_3','DIRECTOR_RESULT_ID_INSTANCE_CONTENT','== QUESTBATTLE0']),
                       ('IsAcceptEvent',['== SEQ_3 and p3 == EOBJECT0']),
                       ('IsAcceptEvent',['== SEQ_4 and p3 == BASE_ID_TERRITORY_TYPE','p2 == OBJ_KIND_PC',
                                         'GetCurrentTerritoryType() == TERRITORYTYPE1'])]:
        require(any(r['args']==[True] and all(term in r.get('condition','') for term in terms)
                    for r in lua['hooks'][hook]['steps']),hook)
    scenes={r['scene']:r['steps'] for r in lua['scenes']}
    for cond in ['p1:IsQuestAccepted(QST_ACCEPT_CHECK_01) == true','p1:IsReward(REWARD_MOUNT_OPEN) == false']:
        require(any(r['method']=='CancelEventScene' and r.get('condition')==cond for r in scenes[0]),'offer gate')
    require([(n,r['args']) for n,seq in scenes.items() for r in seq if r['method']=='YesNoQuestBattle']==[
            (7,[dict(define='QUESTBATTLE0'),True])] and
            all(any(r['method']=='CancelEventScene' and term in r.get('condition','') for r in scenes[7])
                for term in ('< 49','== false')),'prompt cancellation')
    require(any(r['method']=='QuestAccepted' for r in scenes[1]) and
            {'QuestReward','QuestCompleted'}.issubset({r['method'] for r in scenes[12]}),'offer and reward')
    for n,clips in [(1,[117]),(3,[261]),(8,[262]),(11,[294,264])]:
        require([r['cutsceneIds'][0] for r in scenes[n] if r['method']=='PlayCutScene']==clips,'cutscene '+str(n))
    for n in (9,10):
        require([r['speakerKey'] for r in scenes[n] if r['kind']=='talk']==['ADALBERT'],'ambient dialogue')
    require([(r['seq'],r['type']) for r in q['steps']]==[(0,'accept'),(1,'talk'),(2,'talk'),(3,'quest-battle'),
            (4,'enter-area'),(255,'report')],'fixture route')
    listeners={r['seq']:r['listeners'] for r in sheet['objectives']['sequences']}
    require([(i,[r['id'] for r in listeners[i] if r['role']!='present']) for i in (1,2,3,4,255)]==
            [(1,[1006578]),(2,[1006633]),(3,[2002252]),(4,[5020000]),(255,[1006578])],'target roles')
    entry,arrival=q['steps'][3:5]
    obj,=entry['targetEobj']
    place,=[v for v in read('../npcs/140.json')['eobjs'] if v['instanceId']==4301817 and v['eobjBaseId']==2002252]
    require((obj['eobjId'],obj['territoryId'],obj['levelRow'])==(2002252,140,4301817) and
            dist(place['position'],obj['position'])<.01 and entry['questBattleId']==5060,'marker')
    obj.update(layoutInstanceId=4301817,position=place['position'],yaw=place['yaw'],layer=place['layer'],
               evidence='client-layout')
    require(arrival['arrivalTerritory']==140 and [r['scene'] for r in arrival['scenes']]==[11] and
            not arrival['interactions'],'room arrival')
    parts={r['scene']:r for it in doc['interactions'] for r in it['scenes']}
    before={it['headScene']:it for it in doc['interactions']}
    require(parts[7]['startsQuestBattle']['questBattleId']==5060 and
            [r['id'] for r in parts[11]['cutscenes']]==[294,264],'dispatch evidence')
    doc['interactions']=[]
    for step,actor,zone,site,chain in zip(q['steps'],[1006690,1006578,1006633,2002252,5020000,1006578],
                                         [212,140,140,140,140,140],[4259225,4265821,4265831,4301817,None,4265821],
                                         [[0,1],[2],[3],[7],[11],[12]]):
        if step is arrival:
            listener,=[x['actor'] for x in doc['noScene'] if x['sequence']==4 and x['actor']['id']==5020000]
            it=before[11]
            it.update(sequence=4,actor=listener,trigger='enter-territory',arrivalTerritory=140,completesStep=False,
                      nextSequenceOnComplete=None,confidence='inferred-territory',basis=['Victory then return to 140.'],
                      label='INFERRED. Arrival handled by the trial room hook only.',alignCost=None)
        else:
            rule,=step['interactions']
            require(rule['actorId']==actor and [p['scene'] for p in rule['playPlan']]==chain,'fixture interaction')
            if step is entry:
                require(not rule['completesStep'] and rule['startsQuestBattle']['questBattleId']==5060,'no click victory')
                it=before[9]
                it.update(nextSequenceOnComplete=None,actor=dict(it['actor'],define='EOBJECT0'),
                          basis=['SEQ_3 EOBJECT0 and InstanceContent 5060. Only scene 7 prompts.'],
                          label='INFERRED: prompt placement. Requires a separate director result.',alignCost=None)
            else:
                it=before[chain[0]]
                target,=step['targetEnpc']
                npc,=[p for p in read(f'../npcs/{zone}.json')['npcs'] if p['instanceId']==site and p['enpcBaseId']==actor]
                require((target['territoryId'],target['levelRow'],target['enpcBaseId'])==(zone,site,actor) and
                        dist(target['position'],npc['position'])<.01,'NPC')
            rule['placement']=dict(territoryId=zone,levelRow=site)
            for k in ('trigger','headScene','confidence','playPlan','placement','startsQuestBattle','completesStep','hasCutscene'):
                it[k]=rule[k]
        require(it['actor']['id']==actor and it['sequence']==step['seq'] and
                [p['scene'] for p in it['playPlan']]==chain,'dispatch chain')
        it.update(stepType=step['type'],scenes=[parts[n] for n in chain],
                  needsFadeOrZoneMove=any(parts[n]['fadeOutWithoutFadeIn'] for n in chain))
        doc['interactions'].append(it)
    # Scene 8 is a content clip. Never chain it to entry, result, or arrival without timing evidence.
    doc.update(noScene=[r for r in doc['noScene'] if r['sequence']!=4],
               unusedScenes=[dict(scene=n,role='unassigned') for n in (4,5,6,8,9,10)],
               override='Isolated projection. Prompt 7 on EOBJECT0. Scene 8 timing OPEN. Scene 11 on return to 140.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True,stepsWithOrderDpOnly=[2])
    q.update(sceneMapFile='trial/scenes/70057.json')
    q['trial'].update(switch='OF_QB5060',requires='OF_QUEST_TRIAL=70057 and separate verified instance binding',
                      status='OPEN. Data only. No combat registration or synthetic success.',
                      contract=['Reject active 66572 or missing reward 17. Level 49 required.',
                                'Only victory for InstanceContent 5060 advances 3 to 4. Failure stays at 3.',
                                'Return to 140 then finish scene 11 before report. Require one of four reward choices.'],
                      unverified=['Entry and return dispatch','Scene 8 and cutscene 262 timing',
                                  'Host checks for offer gates','Combat actors, placement, phases and victory evidence'])
    return {'trial/70057.json':q,'trial/scenes/70057.json':doc}


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--check',action='store_true')
    mode.add_argument('--write',action='store_true')
    args=parser.parse_args()
    for name,value in build().items():
        path=QUESTS/name
        blob=(json.dumps(value,ensure_ascii=False,indent=1)+'\n').encode()
        require(json.loads(blob)==value,'round trip '+name)
        if args.check:
            require(path.read_bytes()==blob,'stale '+name)
        elif args.write:
            path.write_bytes(blob)
    print('PASS 70057 offline: gate, marker, IC 5060 and return 140. Combat and live OPEN.')
