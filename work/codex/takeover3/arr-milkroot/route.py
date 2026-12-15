"""Regenerate quest 66246 from existing local sheets, maps and scene records."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
QUESTS = ROOT / 'data/original-client/quests'


def read(rel):
    return json.loads((QUESTS/rel).read_bytes())


def require(ok, label):
    if not ok:
        raise ValueError('milkroot: '+label)


def check_trade(script,actor,items):
    # GetEventItems lists visible items, including spent liquid. Only the
    # SEQ_FINISH branch of GetNpcTradeItemInfo defines what the NPC takes.
    branch,=[s for s in script['hooks']['GetNpcTradeItemInfo']['steps'] if s['args']]
    expr,=branch['args']
    table=', '.join(f'{i}={{1={key}, 2=1, 3=false, 4=0, 5=0, 6=0, 7=0, 8=0}}'
                   for i,key in enumerate(items,1))
    require(branch['condition'].endswith('p2 == SEQ_FINISH and p3 == '+actor) and
            expr['expr']=='{'+table+'}[p1]' and
            [script['defines'][k]['value'] for k in items]==list(items.values()),
            f"trade hook {script['questId']}")


def build():
    q=read('e27-gap-order-4/66246.json')
    doc=read('e27-gap-order-4/scenes/66246.json')
    record=read('../../story/msq/quests/66246.json')
    script=read('../../story/scenes/66246.json')
    layout=read('../npcs/152.json')
    check_trade(script,'ACTOR0',{'ITEM1':2000831})
    # The next quest grants its own gift. Its milkroot cannot be carried over.
    check_trade(read('../../story/scenes/66251.json'),'ACTOR2',{'ITEM0':2000573,'ITEM1':2000574})
    require(q['questId']==doc['questId']==record['id']==script['questId']==66246 and
            q['nativeId']==doc['nativeId']==script['nativeId']==record['nativeId'] and
            q['level']==20 and q['requirements']['previous']==[66245] and
            q['capabilities']==['event-enemies'],'quest')
    require([(s['seq'],s['type']) for s in q['steps']]==[(0,'accept'),(1,'talk'),(2,'kill'),(255,'report')],'order')
    require([script['defines'][k]['value'] for k in ('ACTOR0','ACTOR1','EOBJECT0','ENEMY0','ITEM0','ITEM1')]
            ==[1000540,1000766,2001902,4277224,2000571,2000831],'script roles')
    scenes={s['scene']:s['steps'] for s in script['scenes']}
    require(any(s.get('speakerKey')=='ROSA' for s in scenes[2]) and
            any(s['method']=='Inventory' and s['args']==[True] for s in scenes[3]) and
            any(s['method']=='ScenarioMessage' for s in scenes[4]) and
            any(s['method']=='NpcTrade' and s['args'][-1]==1 for s in scenes[5]) and
            any(s['method']=='QuestReward' for s in scenes[6]),'scene roles')
    require(q['rewards']['gil']==1245 and not q['rewards']['optionalItems'],'reward')
    require([(v['eventItemId'],v['var']) for row in doc['eventItemVars'] if row['sequence']==2 for v in row['items']]
            ==[(2000571,'UI8BH'),(2000831,'UI8BL')],'liquid and root counters')
    approach=q['steps'][2]
    enemy,=approach['kills']
    detail=enemy['eventEnemy']['placement']
    require((enemy['bnpcBaseId'],enemy['bnpcNameId'],enemy['eventEnemy']['levelRow'])==(33,33,4277224) and
            (detail['levelId'],detail['object'],detail['territoryId'],detail['levelType'])==(4277224,33,152,9),'enemy row')
    listeners=next(s['listeners'] for s in record['objectives']['sequences'] if s['seq']==2)
    require([(l['id'],l['role'],l.get('layoutInstanceId')) for l in listeners]==
            [(2001902,'present',None),(2001902,'target',None),(33,'enemy',4277224)],'listeners')
    obj,duplicate=approach['targetEobj']
    require(obj==duplicate and (obj['eobjId'],obj['levelRow'])==(2001902,4268415),'one object with two listeners')
    approach.update(type='station-proof',kills=[],targetEobj=[obj])
    q.update(capabilities=[],sceneDispatch='inferred',sceneMapFile='trial/scenes/66246.json',
             trial=dict(switch='OF_QUEST_TRIAL',source='e27-gap-order-4, TC ToDo, zone 152 layout and decoded scene methods',
                        eventEnemies=[enemy],unverified=['Inventory confirmation and popup timing',
                        'Enemy nameplate, encounter and recovery timing','Client confirmation of the one-root trade']))
    q.pop('e27gap4')
    for step,(actor,site,plans) in zip(q['steps'],[(1000540,2339530,[[0,1]]),(1000766,2332547,[[2]]),
                                                 (2001902,4268415,[[3],[4]]),(1000540,2339530,[[5,6]])]):
        seq=step['seq']
        collection,key=('eobjs','eobjBaseId') if seq==2 else ('npcs','enpcBaseId')
        placed,=[p for p in layout[collection] if p['instanceId']==site and p[key]==actor]
        target,=step['targetEobj'] if seq==2 else step['targetEnpc']
        require((target['territoryId'],target['levelRow'])==(152,site) and
                max(abs(a-b) for a,b in zip(placed['position'],target['position']))<.01,'placement '+str(site))
        if seq==2:
            require(placed['layer']=='QST_GaiUsa004','object layer')
            target.update(yaw=placed['yaw'],layer=placed['layer'])
        if seq:
            todo,=[t for t in record['objectives']['todos'] if t['completesSeq']==seq]
            require(todo['levels']==[site] and todo['levelDetails'][0]['object']==actor,'objective')
        mapped=[it for it in doc['interactions'] if it['sequence']==seq]
        require(len(mapped)==len(step['interactions'])==len(plans),'interaction count')
        for it,rule,chain in zip(mapped,step['interactions'],plans):
            require(it['actor']['id']==rule['actorId']==actor and it['playPlan']==rule['playPlan'] and
                    [p['scene'] for p in it['playPlan']]==chain==[s['scene'] for s in it['scenes']],'scene chain')
            it['placement']=rule['placement']=dict(territoryId=152,levelRow=site)
            if seq==2:
                it['stepType']='station-proof'
                it['confidence']=rule['confidence']='inferred-script-role'
                it['basis']=['Inventory opens the item list. ScenarioMessage reports an enemy. Neither grants credit.']
            if seq==255:
                for binding in (it,rule):
                    liquid,root=binding['tradeItems']
                    require((liquid['eventItemId'],root['eventItemId'])==(2000571,2000831),'report items')
                    binding['tradeItems']=[dict(root,count=1)]
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True)
    doc['override']='Trial only. The host consumes liquid before recovery. Report one recovered root.'
    return {'trial/66246.json':q,'trial/scenes/66246.json':doc}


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
    print('PASS 66246: zone 152, inventory 3, popup 4, enemy 4277224, one root in trade 5, reward 6')
