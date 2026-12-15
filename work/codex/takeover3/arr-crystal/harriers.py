"""Opt-in 65613. No arguments verifies the trial in memory."""
import argparse
import json
from math import dist
from pathlib import Path

QUESTS = Path(__file__).resolve().parents[4] / 'data/original-client/quests'


def read(name):
    return json.loads((QUESTS / name).read_bytes())


def require(ok, what):
    if not ok:
        raise ValueError('65613: ' + what)


def build():
    q, = [v for v in read('definitions-e25d.json')['quests'] if v['questId'] == 65613]
    doc = read('scenes/65613.json')
    lua = read('../../story/scenes/65613.json')
    sheet = read('../../story/msq/quests/65613.json')
    require(sheet['id']==lua['questId']==doc['questId']==65613 and q['level']==50 and
            q['requirements']['previous']==[65611] and
            [v['id'] for v in read('../../story/msq/quests/65614.json')['requirements']['previousQuests']]==[65613],
            'handoff')
    for rew in (q['rewards'],sheet['rewards']):
        require(rew['gil']==799 and rew['expFactor']==20 and not rew['items'] and not rew['optionalItems'],'reward')
    scenes={r['scene']:r['steps'] for r in lua['scenes']}
    steps={s['seq']:s for s in q['steps']}
    require(list(steps)==doc['sequences']==[0,1,2,3,4,5,6,7,255],'route')
    defs={k:v.get('value') for k,v in lua['defines'].items()}
    for method,index in [('QuestOffer',0),('QuestAccepted',2),('QuestReward',41),('QuestCompleted',41)]:
        require([i for i,v in scenes.items() if any(s['method']==method for s in v)]==[index],method)
    require([v['args'] for v in scenes[0] if v['method']=='return']==[[1],[0],[]] and
            [v['cutsceneIds'] for v in scenes[1] if v['method']=='PlayCutScene']==[[613]],'offer and 613')
    for i in (2,36):
        require([v['method'] for v in scenes[i] if v['method'] in ('FadeIn','FadeOut')][-1]=='FadeOut','tail fade')
    layout=read('../npcs/155.json')
    hooks=lua['hooks']['IsAcceptEvent']['steps']
    for seq,order in [(3,['EOBJECT0','ACTOR4','EOBJECT1','EOBJECT2','EOBJECT3']),
                      (5,['EVENTRANGE0','ENEMY0','ENEMY1','EOBJECT4'])]:
        require([h['condition'].split()[-1] for h in hooks if h['args']==[True] and
                 f'== SEQ_{seq} and' in h.get('condition','')][:len(order)]==order,'listener order')
    marks={v['eobjBaseId']:v for v in layout['eobjs'] if v['layer']=='QST_GaiUse409'}
    footprint=marks[2004657]
    require(footprint['instanceId']==5040259 and [v['id'] for v in sheet['objectives']['todos'][2]['targets']]==
            [defs['EOBJECT0']]==[2004657] and scenes[12][0]['method']=='SystemTalk' and
            '東南方' in scenes[12][0]['text'] and scenes[12][-1]['args']==[],'footprint')
    for i in (14,15,16):
        require([v['method'] for v in scenes[i]]==['return'],'ambient prints')
    obj,=[v for v in steps[3]['targetEobj'] if v['eobjId']==2004657]
    obj.update(territoryId=155,levelRow=5040259,layoutInstanceId=5040259,layer=footprint['layer'],
               yaw=footprint['yaw'],position=footprint['position'],evidence='TC quest target and QST_GaiUse409')
    lookup=read('../../../work/codex/lookups/05-event-actions.json')['declared_parameter_ids']
    search,=[v for v in lookup if v['id']==defs['EVENT_ACTION_SEARCH']==1]
    action=search['row']
    require(any(v['quest']==65613 and v['symbol']=='EVENT_ACTION_SEARCH' for v in search['uses']) and
            (action['CastTime'],action['StartAnimation'],action['LoopAnimation'],action['EndAnimation'])==
            (2,80,81,82),'search action')
    steps[3].update(targetEobj=[obj],eventActionId=1,eventAction=action)
    steps[4]['targetEobj']=[]
    ring,=[r for r in read('range-triggers.json')['rows'] if r['questId']==65613]
    require((ring['seq'],ring['territory'],ring['layer'],ring['eventType'],ring['shape'],ring['serverEffect'])==
            (5,155,'QST_GaiUse409',10,'cylinder','none') and ring['levelRow']==defs['EVENTRANGE0']==5040702
            and ring['levelRadius']==ring['matrix'][0]==ring['matrix'][10]==6 and
            dist(ring['centre'],ring['matrix'][12:15])<.01 and dist(marks[2004659]['position'],ring['centre'])<.3,
            'ambush radius and warning')
    msg,ret=scenes[25]
    require(msg['method']=='LogMessage' and msg['args']==[dict(define='LOG_MSG_EVENT_POP_MESSAGE')] and
            'IsBattleNpcOwner' in msg['condition'] and 'IsBattleNpcTriggerOwner' in msg['condition'] and
            ret['method']=='return' and ret['args']==[],'warning only')
    todo=sheet['objectives']['todos'][4]
    require(todo['qty']==steps[5]['todos'][0]['qty']==2 and
            lua['hooks']['GetTodoArgs']['steps'][5]['args']==[0,0],'two targets, no visible counter')
    # The e27 replacement lost ENEMY1. Only borrow its candidate evidence for ENEMY0.
    ref,=read('e27-gap-data-5/65613.json')['e27']['resolved']
    require((ref['levelRow'],ref['bnpcBaseId'],ref['bnpcNameId'],ref['label'])==(5040708,726,3182,'INFERRED')
            and [r['distanceM'] for r in ref['observations']]==[.03,3.23],'reference')
    targets=[v for v in todo['targets'] if v['kind']=='BNpcBase']
    enemies=steps[5]['kills']
    levels=read('../spawns/155.json')['separate']['levelSheet']
    # Positions observed in the local community catalogue battle_npc_observations.jsonl.gz (one-based lines).
    observed={5040708:[(347334,[-181.65869,219.7991,446.4331]),(466232,[-182.80013,220.10403,443.45312])],
              5040710:[(305142,[-186.7808,221.08884,432.4392])]}
    for i,(key,base,target,enemy) in enumerate(zip([5040708,5040710],[726,3122],targets,enemies,strict=True)):
        level,=[v for v in levels if v['levelRowId']==key]
        event=enemy['eventEnemy']
        place=event['placement']
        require(key==target['layoutInstanceId']==defs[f'ENEMY{i}']==place['levelId']==event['levelRow'] and
                base==level['bnpcBase']['value']==enemy['bnpcBaseId']==place['object']==target['id'] and
                place['territoryId']==155 and place['levelType']==9 and dist(place['position'],level['position'])<.01
                and abs(place['yaw']-level['yaw'])<.001,'placement')
        require(all(dist(pos,place['position'])<place['radius'] for _,pos in observed[key])
                and enemy['bnpcNameId'] in (None,3182),'candidate distance')
        evidence='INFERRED community observation lines '+', '.join(str(line) for line,_ in observed[key])
        enemy.update(seq=5,rangeLevelRow=5040702,level=50,qty=1,qtySource='one distinct placement',todoIndex=4,
                     counter=None,bnpcNameId=3182,name=ref['name'],nameEvidence=evidence)
    steps[5].update(type='station-proof',eventRange=ring,kills=[],targetEobj=[])
    route=[(0,1009996,5036018,[0,1,2]),(1,1009997,5036019,[5]),(2,1010148,5040252,[8]),
           (3,2004657,5040259,[12]),(4,1010149,5040285,[19]),(5,5040702,5040702,[25]),
           (6,1010150,5040289,[33]),(7,1010151,5040290,[36]),(255,1010191,5040743,[41])]
    active=[]
    roles={s['scene']:s['role'] for it in doc['interactions'] for s in it['scenes']}
    roles.update({s['scene']:s['role'] for s in doc['unusedScenes']})
    for seq,actor,key,plan in route:
        st=steps[seq]
        rule,=[v for v in st['interactions'] if v['headScene']==plan[0]]
        it,=[v for v in doc['interactions'] if v['sequence']==seq and v['headScene']==plan[0]]
        require(rule['playPlan']==it['playPlan'] and [v['scene'] for v in rule['playPlan']]==plan
                and rule['completesStep']==it['completesStep']==(seq!=5),'plan')
        if seq==5:
            require(it['actor']['id']==rule['actorId']==2004659,'old warning')
            rule.update(actorId=key,trigger='area-enter',confidence='e27-inferred')
            it.update(actor=dict(id=key,define='EVENTRANGE0',name=None,listenerKind='area'),
                      trigger='area-enter',stepType='station-proof',confidence='e27-inferred',
                      basis=['INFERRED warning at EVENTRANGE0'])
        elif seq==3:
            it['confidence']=rule['confidence']='e27-inferred'
            it['basis']=['Unique footprint target, southeast line and journal']
        else:
            npc,=st['targetEnpc']
            row,=[v for v in layout['npcs'] if v['enpcBaseId']==actor and v['instanceId']==key]
            require(npc['levelRow']==key and npc['enpcBaseId']==actor and
                    dist(npc['position'],row['position'])<.01,'npc')
        require(rule['actorId']==it['actor']['id']==actor,'actor')
        if seq==0:
            for r in (rule,it):
                r['playPlan'][1]['when']=dict(returnIndex=0,op='==',value=1,meaning='offer accepted')
        if seq in (0,7):
            it['scenes'][-1]['fadeOutWithoutFadeIn']=True
            it['needsFadeOrZoneMove']=True
        rule['placement']=it['placement']=dict(territoryId=155,levelRow=key)
        st['interactions']=[rule]
        active.append(it)
    doc['interactions']=active
    used={s['scene'] for it in active for s in it['scenes']}
    doc['unusedScenes']=[dict(scene=i,role=roles[i]) for i in sorted(scenes) if i not in used]
    doc['noScene']=[v for v in doc['noScene'] if v['sequence']!=5]
    q.update(sceneMapFile='trial/scenes/65613.json',gates=[],capabilities=[],sceneDispatch='inferred',
             trial=dict(switch='OF_HARRIERS',requires='OF_QUEST_TRIAL=65613',eventEnemies=enemies,
                        source='TC objectives, scenes, layouts, Level, e27-gap-data-5 and community observations',
                        contract=['Only footprint 2004657 advances. Range 5040702 warning is not a defeat.',
                                  'Require two distinct defeats. No visible kill counter.'],
                        unverified=['Both defeats required together, name 3182, levels and wave timing inferred.',
                                    'Search duration units, acceptance 613 and fades in 2/36 require live checks.']))
    doc.update(override='Trial only. Preserve both enemy slots. Never count decorative footprints.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True,stepsWithOrderDpOnly=[])
    return {'trial/65613.json':q,'trial/scenes/65613.json':doc}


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
    print('PASS 65613: offer gate, one footprint, two separate enemy rows, report. Live OPEN.')
