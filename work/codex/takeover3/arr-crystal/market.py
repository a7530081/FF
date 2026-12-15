"""Opt-in 65900. No arguments verifies the trial in memory."""
import argparse
import json
from math import dist
from pathlib import Path

QUESTS = Path(__file__).resolve().parents[4] / 'data/original-client/quests'


def read(name):
    return json.loads((QUESTS / name).read_bytes())


def require(ok, what):
    if not ok:
        raise ValueError('65900: ' + what)


def build():
    q, = [v for v in read('definitions-e25d.json')['quests'] if v['questId'] == 65900]
    gap=read('e27-gap-data-5/65900.json')
    doc=read('scenes/65900.json')
    lua=read('../../story/scenes/65900.json')
    sheet=read('../../story/msq/quests/65900.json')
    require(sheet['id']==lua['questId']==doc['questId']==gap['questId']==65900 and q['level']==50 and
            q['requirements']['previous']==[65899] and q['requirements']['categoryId']==142 and
            [v['id'] for v in read('../../story/msq/quests/65901.json')['requirements']['previousQuests']]==[65900],
            'handoff')
    for rew in (q['rewards'],sheet['rewards']):
        require(rew['gil']==958 and rew['expFactor']==20 and not rew['items'] and not rew['optionalItems'],'reward')
    scenes={r['scene']:r['steps'] for r in lua['scenes']}
    steps={s['seq']:s for s in q['steps']}
    require(list(steps)==doc['sequences']==[0,1,2,3,255],'route')
    defs={k:v.get('value') for k,v in lua['defines'].items()}
    for method,index in [('QuestOffer',0),('QuestAccepted',1),('QuestReward',12),('QuestCompleted',12)]:
        require([i for i,v in scenes.items() if any(s['method']==method for s in v)]==[index],method)
    require([v['args'] for v in scenes[0] if v['method']=='return']==[[1],[0],[]] and
            all([v['args'] for v in scenes[i] if v['method']=='return']==[[]] for i in (1,3,4,11)),
            'offer and return values')
    require(all(any(v['method']=='LogMessage' and v['args']==[dict(define='LOG_MSG_EVENT_POP_MESSAGE')]
                    for v in scenes[i]) for i in range(5,10)) and [v['method'] for v in scenes[10]]==['return'],
            'warnings are not wait or reward scenes')
    require([defs[v['args'][0]['define']] for v in scenes[11] if v['method']=='CreateCharacter']==[1010849,1010848]
            and any(v['method']=='PlayQuestGimmickReaction' for v in scenes[11]),'gimmick and witnesses')
    for i in (11,12):
        require([v['method'] for v in scenes[i] if v['method'] in ('FadeIn','FadeOut')]==['FadeIn','FadeOut'],'fade order')
    layout=read('../npcs/145.json')
    todo=sheet['objectives']['todos'][1]
    require(todo['qty']==steps[2]['todos'][0]['qty']==4 and steps[2]['todos'][0]['counter'] is None,
            'four distinct objectives without a HUD counter')
    targets=[v for v in todo['targets'] if v['kind']=='BNpcBase']
    levels=read('../spawns/145.json')['separate']['levelSheet']
    enemies=gap['steps'][2]['kills']
    refs=[r for r in gap['e27']['resolved'] if r.get('kind')=='kill-name']
    for i,(base,target,enemy,ref,source) in enumerate(zip([363,372,364,2844],targets,enemies,refs,steps[2]['kills'],strict=True)):
        key=5589283+i
        level,=[v for v in levels if v['levelRowId']==key]
        event=enemy['eventEnemy']
        place=event['placement']
        require(key==target['layoutInstanceId']==defs[f'ENEMY{i}']==place['levelId']==event['levelRow']==ref['levelRow']
                and base==level['bnpcBase']['value']==enemy['bnpcBaseId']==place['object']==target['id']==ref['bnpcBaseId']
                and place==source['eventEnemy']['placement'] and place['territoryId']==145 and place['levelType']==9
                and dist(place['position'],level['position'])<.01 and abs(place['yaw']-level['yaw'])<.001,'placement')
        require(ref['label']=='INFERRED' and enemy['bnpcNameId']==ref['bnpcNameId']==(3333 if i==3 else 3332)
                and ref['observations'] and 'INFERRED' in enemy['nameEvidence'],'candidate name')
        enemy.update(seq=2,level=50,qty=1,qtySource='one distinct placement',todoIndex=1,counter=None)
    steps[2].update(type='station-proof',kills=[])
    listeners={r['seq']:r['listeners'] for r in sheet['objectives']['sequences']}
    for seq,actor in [(3,2005112),(255,1010849)]:
        require([v['id'] for v in listeners[seq] if v['role']=='area-target']==[actor],'active targets')
    wait,=[v for v in layout['eobjs'] if v['eobjBaseId']==defs['EOBJECT0']==2005112 and v['layer']=='QST_GaiUse502']
    require(wait['instanceId']==5581446,'wait placement')
    lookup=read('../../../work/codex/lookups/05-event-actions.json')['declared_parameter_ids']
    action,=[v for v in lookup if v['id']==defs['EVENT_ACTION_WAITING2_MIDDLE']==12]
    require(any(v['quest']==65900 and v['symbol']=='EVENT_ACTION_WAITING2_MIDDLE' for v in action['uses']) and
            action['row']['CastTime']==5,'waiting action')
    obj,=steps[3]['targetEobj']
    require(obj['eobjId']==2005112,'object')
    obj.update(territoryId=145,levelRow=5581446,layoutInstanceId=5581446,layer=wait['layer'],
               yaw=wait['yaw'],position=wait['position'],evidence='TC quest target and QST_GaiUse502')
    steps[3].update(eventActionId=12,eventAction=action['row'],areaRows=[])
    steps[255]['targetEobj']=[]
    route=[(0,1010845,5572612,[0,1]),(1,1010846,5580511,[3]),(2,1010847,5580512,[4]),
           (3,2005112,5581446,[11]),(255,1010849,5580513,[12])]
    active=[]
    byhead={it['headScene']:it for it in doc['interactions']}
    roles={s['scene']:s['role'] for it in doc['interactions'] for s in it['scenes']}
    roles.update({s['scene']:s['role'] for s in doc['unusedScenes']})
    for seq,actor,key,plan in route:
        st=steps[seq]
        it=byhead[8 if seq==3 else plan[0]]
        rule,=[v for v in st['interactions'] if v['actorId']==actor]
        require(rule['actorId']==it['actor']['id']==actor and it['sequence']==seq,'actor')
        if seq==3:
            # Replace the warning while keeping the actual object listener and trigger.
            it.update(scenes=byhead[11]['scenes'],nextSequenceOnComplete=255,
                      basis=['INFERRED wait at EOBJECT0 followed by scene 11 creating ACTOR4 and ACTOR5'])
            it.pop('alignCost',None)
            for r in (it,rule):
                r.update(headScene=11,playPlan=byhead[11]['playPlan'],completesStep=True,confidence='e27-inferred')
        else:
            npc,=st['targetEnpc']
            row,=[v for v in layout['npcs'] if v['enpcBaseId']==actor and v['instanceId']==key]
            if seq==255:
                require(gap['receiver']['levelRow']==key and row['layer']=='QST_GaiUse502','receiver placement')
                npc.update(territoryId=145,levelRow=key,position=row['position'],evidence='TC QST_GaiUse502')
                q['receiver']=npc.copy()
            require(npc['levelRow']==key and npc['enpcBaseId']==actor and
                    dist(npc['position'],row['position'])<.01,'npc')
        require(rule['playPlan']==it['playPlan'] and [v['scene'] for v in rule['playPlan']]==plan
                and rule['completesStep']==it['completesStep']==(seq!=2),'plan')
        if seq==2:
            it.update(stepType='station-proof',basis=['ACTOR3 dialogue precedes four ENEMY listeners'])
            it['confidence']=rule['confidence']='e27-inferred'
        if seq in (3,255):
            it['scenes'][-1]['fadeOutWithoutFadeIn']=True
            it['needsFadeOrZoneMove']=True
        rule['placement']=it['placement']=dict(territoryId=145,levelRow=key)
        st['interactions']=[rule]
        st['scenes']=[{k:v[k] for k in ('scene','offer','accepted','reward','completed')} for v in it['scenes']]
        active.append(it)
    doc['interactions']=active
    used={s['scene'] for it in active for s in it['scenes']}
    doc['unusedScenes']=[dict(scene=i,role=roles[i]) for i in sorted(scenes) if i not in used]
    doc['noScene']=[v for v in doc['noScene'] if v['sequence']!=2]
    q.update(sceneMapFile='trial/scenes/65900.json',gates=[],capabilities=[],sceneDispatch='inferred',
             trial=dict(switch='OF_MARKET',requires='OF_QUEST_TRIAL=65900',eventEnemies=enemies,
                        source='TC objectives, scenes, layouts, Level, e27-gap-data-5',
                        contract=['Talk to ACTOR3 before credit. Require four distinct placements.',
                                  'Use EOBJECT0 instance 5581446, never the map search radius.'],
                        unverified=['Enemy names, levels, spawn timing and combat progression inferred.',
                                    'Verify waiting action, scene 11, both tail fades and reward return.']))
    doc.update(override='Trial only. Exclude combat warnings and passive listeners from progression.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True,stepsWithOrderDpOnly=[])
    return {'trial/65900.json':q,'trial/scenes/65900.json':doc}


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
    print('PASS 65900: 4 distinct placements, wait 11, report 12. Live OPEN.')
