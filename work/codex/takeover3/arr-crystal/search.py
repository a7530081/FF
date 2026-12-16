# Offline search trial. Without options, check source evidence in memory only.
import argparse
import json
from math import dist
from pathlib import Path

QUESTS = Path(__file__).resolve().parents[4] / 'data/original-client/quests'


def read(name):
    return json.loads((QUESTS / name).read_bytes())


def require(ok, what):
    if not ok:
        raise ValueError('65956: ' + what)


def build():
    q=read('e27-gap-cap-2/65956.json')
    gap=q.pop('e27')
    doc=read('scenes/65956.json')
    lua=read('../../story/scenes/65956.json')
    sheet=read('../../story/msq/quests/65956.json')
    require(q['questId']==sheet['id']==doc['questId']==lua['questId']==65956 and
            q['level']==sheet['requirements']['classJobLevel']==50 and q['requirements']['categoryId']==142 and
            q['requirements']['previous']==[v['id'] for v in sheet['requirements']['previousQuests']]==[70127]
            and not q['gates'],'handoff')
    for rewards in (q['rewards'],sheet['rewards']):
        require(rewards['gil']==517 and rewards['expFactor']==20 and not rewards['items']
                and not rewards['optionalItems'],'rewards')
    defs={k:v.get('value') for k,v in lua['defines'].items()}
    scenes={s['scene']:s['steps'] for s in lua['scenes']}
    for method,index in [('QuestOffer',0),('QuestAccepted',1),('QuestReward',7),('QuestCompleted',7)]:
        require([i for i,v in scenes.items() if any(s['method']==method for s in v)]==[index],method)
    require([s['args'] for s in scenes[0] if s['method']=='return']==[[1],[0],[]] and
            all([s['args'] for s in scenes[i] if s['method']=='return']==[[]] for i in [1,3,5,6]),'scene returns')
    require([s['method'] for s in scenes[3]]==['LookAt','SystemTalk','return'] and
            [s['method'] for s in scenes[2]]==['return'],'object scene')
    check=lua['hooks']['IsAcceptEvent']['steps'][0]
    require(check['args']==[False] and check['condition']==
            'p1:GetQuestSequence(p0:GetQuestId()) == SEQ_1 and p3 == EOBJECT0 and 1 <= p1:GetQuestUI8AL(p0:GetQuestId())','counter')
    actions=read('../../../work/codex/lookups/05-event-actions.json')['declared_parameter_ids']
    action,=[v for v in actions if v['id']==defs['EVENT_ACTION_LOOKOUT_LONG']==41]
    spec=action['row']
    require(any(v['quest']==65956 and v['symbol']=='EVENT_ACTION_LOOKOUT_LONG' for v in action['uses']) and
            [spec[k] for k in ('CastTime','StartAnimation','LoopAnimation','EndAnimation')]==[10,175,176,177],'action declaration')
    steps={s['seq']:s for s in q['steps']}
    require(list(steps)==doc['sequences']==[0,1,2,3,255] and [s['type'] for s in steps.values()]==
            ['accept','interact-eobj','talk','talk','report'],'steps')
    require([t['id'] for s in sheet['objectives']['sequences'] if s['seq']==1
             for t in s['listeners'] if t['role']=='target']==[2005060],'target')
    layout={i:read(f'../npcs/{i}.json') for i in (156,351)}
    marker,=[v for v in layout[351]['eobjs'] if v['eobjBaseId']==defs['EOBJECT0']==2005060
             and v['layer']=='QST_GaiUse608']
    obj,=steps[1]['targetEobj']
    require(marker['instanceId']==obj['levelRow']==5607483 and obj['territoryId']==351 and
            obj['eobjId']==2005060 and dist(marker['position'],obj['position'])<.01 and
            dict(questId=65956,seq=1,role='target') in marker['questUses'],'marker placement')
    obj.update(layoutInstanceId=marker['instanceId'],position=marker['position'],yaw=marker['yaw'],
               layer=marker['layer'],evidence='TC listener and QST_GaiUse608')
    steps[1].update(eventActionId=41,eventAction=spec,areaRows=[])
    require(steps[1]['todos'][0]['counter']=='UI8AL' and obj['radius']==1,'object counter')
    route=[(0,351,1010897,5579058,[0,1]),(1,351,2005060,5607483,[3]),(2,351,1011612,5607515,[5]),
           (3,156,1010979,5607484,[6]),(255,351,1008969,4725177,[7])]
    active=[]
    roles={s['scene']:s['role'] for it in doc['interactions'] for s in it['scenes']}
    roles.update({s['scene']:s['role'] for s in doc['unusedScenes']})
    for seq,zone,actor,row,plan in route:
        st=steps[seq]
        rule,=[v for v in st['interactions'] if v['completesStep']]
        it,=[v for v in doc['interactions'] if v['sequence']==seq and v['completesStep']]
        require(it['actor']['id']==rule['actorId']==actor and it['playPlan']==rule['playPlan'] and
                [v['scene'] for v in rule['playPlan']]==plan and [v['scene'] for v in it['scenes']]==plan,'actor scenes')
        if seq!=1:
            npc,=st['targetEnpc']
            ref,=[v for v in layout[zone]['npcs'] if v['instanceId']==row and v['enpcBaseId']==actor]
            if seq==3:
                fix,=gap['resolvedPlacements']
                require(npc['levelRow'] is None and ref['layer']=='QST_GaiUse608' and
                        ref['levelRow']['row']==fix['levelRow']==row and fix['id']==actor and
                        ref['levelRow']['territory']==fix['territoryId']==zone and
                        dist(ref['position'],fix['position'])<.01,'Tataru placement')
                npc.update(territoryId=zone,levelRow=row,position=ref['position'],evidence='TC Level and QST_GaiUse608')
            require(npc['levelRow']==row and npc['enpcBaseId']==actor and npc['territoryId']==zone and
                    dist(npc['position'],ref['position'])<.01,'npc placement')
        if seq ==0:
            tail=it['playPlan'][-1]
            gate=tail['when']
            require(tail['playAfter']==plan[0] and (gate['returnIndex'],gate['op'],gate['value'])==(0,'==',1),'consent')
        if seq in (0,255):
            fades=[v['method'] for v in scenes[plan[-1]] if v['method'] in ('FadeIn','FadeOut')]
            require(fades and fades[-1]=='FadeOut','fade')
            it['scenes'][-1]['fadeOutWithoutFadeIn']=True
            it['needsFadeOrZoneMove']=True
        rule['placement']=it['placement']=dict(territoryId=zone,levelRow=row)
        st['interactions']=[rule]
        st['scenes']=[{k:v[k] for k in ('scene','offer','accepted','reward','completed')} for v in it['scenes']]
        active.append(it)
    doc['interactions']=active
    used={s['scene'] for it in active for s in it['scenes']}
    doc['unusedScenes']=[dict(scene=i,role=roles[i]) for i in sorted(scenes) if i not in used]
    doc.update(override='OF_SEARCH65956 only. Actions and fades unverified.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True)
    require(q['capabilities']==['eobj-interact'],'capabilities')
    q.update(sceneMapFile='trial/scenes/65956.json',sceneDispatch='inferred',
             trial=dict(switch='OF_SEARCH65956',requires='OF_QUEST_TRIAL=65956',source='TC objectives, layouts, scenes, gap-cap-2',
                        unverified=['Action 41 declared, scene 3 binding inferred.','Check fades 1 and 7.']))
    return {'trial/65956.json':q,'trial/scenes/65956.json':doc}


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
    print('PASS 65956: marker 5607483 and NPC 5607484. Action binding inferred. Live OPEN.')
