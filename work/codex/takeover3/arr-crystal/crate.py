# Offline crate hand-in. Without options, check source evidence in memory only.
import argparse
import json
from math import dist
from pathlib import Path

QUESTS = Path(__file__).resolve().parents[4] / 'data/original-client/quests'


def read(name):
    return json.loads((QUESTS / name).read_bytes())


def require(ok, what):
    if not ok:
        raise ValueError('65901: ' + what)


def build():
    q=read('e27-gap-order-6/65901.json')
    doc=read('scenes/65901.json')
    lua=read('../../story/scenes/65901.json')
    sheet=read('../../story/msq/quests/65901.json')
    require(q['questId']==sheet['id']==doc['questId']==lua['questId']==65901 and
            q['level']==sheet['requirements']['classJobLevel']==50 and q['requirements']['categoryId']==142 and
            q['requirements']['previous']==[v['id'] for v in sheet['requirements']['previousQuests']]==[65900]
            and not q['gates'],'handoff')
    for rewards in (q['rewards'],sheet['rewards']):
        require(rewards['gil']==1077 and rewards['expFactor']==20 and not rewards['items']
                and not rewards['optionalItems'],'rewards')
    defs={k:v.get('value') for k,v in lua['defines'].items()}
    scenes={s['scene']:s['steps'] for s in lua['scenes']}
    for method,index in [('QuestOffer',0),('QuestAccepted',1),('NpcTrade',9),('QuestReward',16),('QuestCompleted',16)]:
        require([i for i,v in scenes.items() if any(s['method']==method for s in v)]==[index],method)
    require([s['args'] for s in scenes[0] if s['method']=='return']==[[1],[0],[]] and
            all([s['args'] for s in scenes[i] if s['method']=='return']==[[]] for i in [1,5,10,15]),'scene returns')
    trade,=[s for s in scenes[9] if s['method']=='NpcTrade']
    require(trade['args']==[{'define':'NPC_TRADE_INVENTORY_MODE_EVENT'},None,None,1] and
            any(s['method']=='return' and s.get('condition')==f"ret#{trade['id']} == 1" and
                s['args']==[{'result':trade['id']}] for s in scenes[9]),'trade confirmation')
    item,=sheet['itemsUsed']
    require(item['instruction']=='ITEM0' and item['eventItemId']==defs['ITEM0']==2001498,'event item')
    steps={s['seq']:s for s in q['steps']}
    require(list(steps)==doc['sequences']==[0,1,2,3,255] and [s['type'] for s in steps.values()]==
            ['accept','interact-eobj','deliver-item','talk','report'],'steps')
    listeners={s['seq']:s['listeners'] for s in sheet['objectives']['sequences']}
    require([t['id'] for t in listeners[1] if t['role']=='area-target']==[2005113] and
            any(t['id']==2005114 and t['role']=='present' for t in listeners[1]),'box target')
    layout={i:read(f'../npcs/{i}.json') for i in (145,131,351)}
    box,=[v for v in layout[145]['eobjs'] if v['eobjBaseId']==defs['EOBJECT1']==2005113 and v['layer']=='QST_GaiUse503']
    require(box['instanceId']==5581649 and any(v['instanceId']==5581764 and v['eobjBaseId']==defs['EOBJECT0']==2005114
            for v in layout[145]['eobjs']),'crate and scenery')
    action,=[v for v in read('../../../work/codex/lookups/05-event-actions.json')['declared_parameter_ids']
             if v['id']==defs['EVENT_ACTION_SEARCH_SHORT']==2]
    require(action['row']['CastTime']==2 and any(u['quest']==65901 and u['symbol']=='EVENT_ACTION_SEARCH_SHORT'
            for u in action['uses']),'search action')
    obj,=[v for v in steps[1]['targetEobj'] if v['eobjId']==2005113]
    obj.update(territoryId=145,levelRow=5581649,layoutInstanceId=5581649,position=box['position'],
               yaw=box['yaw'],layer=box['layer'],evidence='TC quest listener and QST_GaiUse503')
    steps[0]['targetEobj']=[]
    steps[1].update(targetEobj=[obj],eventActionId=2,eventAction=action['row'],areaRows=[])
    route=[(0,145,1010849,5580513,[0,1]),(1,145,2005113,5581649,[5]),(2,131,1010850,5578497,[9,10]),
           (3,131,1010853,5578355,[15]),(255,351,1010891,5579029,[16])]
    active=[]
    roles={s['scene']:s['role'] for it in doc['interactions'] for s in it['scenes']}
    roles.update({s['scene']:s['role'] for s in doc['unusedScenes']})
    for seq,zone,actor,row,plan in route:
        st=steps[seq]
        rule,=[v for v in st['interactions'] if v['completesStep']]
        it,=[v for v in doc['interactions'] if v['sequence']==seq and v['completesStep']]
        require(it['actor']['id']==rule['actorId']==actor and it['playPlan']==rule['playPlan'] and
                [v['scene'] for v in rule['playPlan']]==plan and [v['scene'] for v in it['scenes']]==plan,'actor scenes')
        if seq==1:
            basis=rule['e27Basis']
            require(basis['rule']=='equiv-empty' and basis['use']==5 and
                    all([s['method'] for s in scenes[i]]==['return'] for i in basis['pool']),'empty scene group')
            it.update(basis=['INFERRED empty-handler equivalent group, gap-order-6'],confidence='e27-inferred')
            rule['confidence']='e27-inferred'
        else:
            npc,=st['targetEnpc']
            ref,=[v for v in layout[zone]['npcs'] if v['instanceId']==row and v['enpcBaseId']==actor]
            require(npc['levelRow']==row and npc['enpcBaseId']==actor and npc['territoryId']==zone and
                    dist(npc['position'],ref['position'])<.01,'npc placement')
        if seq in (0,2):
            tail=it['playPlan'][-1]
            gate=tail['when']
            require(tail['playAfter']==plan[0] and (gate['returnIndex'],gate['op'],gate['value'])==(0,'==',1),'consent')
        if seq==2:
            require(it['tradeItems']==rule['tradeItems'] and [v['eventItemId'] for v in it['tradeItems']]==[2001498],
                    'trade item')
        if seq in (2,3):
            require([v['method'] for v in scenes[plan[-1]] if v['method'] in ('FadeIn','FadeOut')]==
                    ['FadeIn','FadeOut']*(2 if seq==2 else 1),'fade order')
            it['scenes'][-1]['fadeOutWithoutFadeIn']=True
            it['needsFadeOrZoneMove']=True
        rule['placement']=it['placement']=dict(territoryId=zone,levelRow=row)
        st['interactions']=[rule]
        st['scenes']=[{k:v[k] for k in ('scene','offer','accepted','reward','completed')} for v in it['scenes']]
        active.append(it)
    doc['interactions']=active
    used={s['scene'] for it in active for s in it['scenes']}
    doc['unusedScenes']=[dict(scene=i,role=roles[i]) for i in sorted(scenes) if i not in used]
    doc.update(override='Trial only. Keep active listeners and the confirmed trade branch.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True,stepsWithOrderDpOnly=[])
    q.pop('e27')
    q.update(sceneMapFile='trial/scenes/65901.json',capabilities=['hand-over','eobj-interact'],sceneDispatch='inferred',
             trial=dict(switch='OF_CRATE',requires='OF_QUEST_TRIAL=65901',source='TC objectives, layouts, scenes, gap-order-6',
                        unverified=['Empty handler 5 and search timing inferred. Verify trade and fades after scenes 10 and 15.']))
    return {'trial/65901.json':q,'trial/scenes/65901.json':doc}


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
    print('PASS 65901: box 5581649, action 2, item 2001498, trade 9 to 10. Live OPEN.')
