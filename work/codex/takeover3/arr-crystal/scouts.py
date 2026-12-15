"""Opt-in 66894. No arguments verifies the trial in memory."""
import argparse
import json
from math import dist
from pathlib import Path

QUESTS = Path(__file__).resolve().parents[4] / 'data/original-client/quests'


def read(name):
    return json.loads((QUESTS / name).read_bytes())


def require(ok, what):
    if not ok:
        raise ValueError('66894: ' + what)


def build():
    q, = [v for v in read('definitions-e25d.json')['quests'] if v['questId'] == 66894]
    doc = read('scenes/66894.json')
    lua = read('../../story/scenes/66894.json')
    sheet = read('../../story/msq/quests/66894.json')
    require(sheet['id']==lua['questId']==doc['questId']==66894 and q['level']==50 and
            q['requirements']['categoryId']==142 and q['requirements']['previous']==[66892] and
            [v['id'] for v in read('../../story/msq/quests/66895.json')['requirements']['previousQuests']]==[66894],
            'handoff')
    for rew in (q['rewards'],sheet['rewards']):
        require(rew['gil']==1502 and rew['expFactor']==20 and
                [(r['itemId'],r['count']) for r in rew['items']]==[(7059,5)] and
                [(r['itemId'],r['count']) for r in rew['optionalItems']]==[(6247,1),(6248,1),(6249,1),(5825,2)], 'rewards')
    defs = {k:v.get('value') for k,v in lua['defines'].items()}
    scenes = {r['scene']:r['steps'] for r in lua['scenes']}
    steps = {s['seq']:s for s in q['steps']}
    require(list(steps)==[0,1,2,3,255] and doc['sequences']==[0,1,2,255] and
            [v['qty'] for v in sheet['objectives']['todos']]==[1,3,2,1], 'steps')
    require(defs['QST_ACCEPT_CHECK']==66893 and any(v['method']=='CancelEventScene' and
            'IsQuestAccepted(QST_ACCEPT_CHECK)' in v.get('condition','') for v in scenes[0]), 'conflict')
    for i,method in [(0,'QuestOffer'),(1,'QuestAccepted'),(2,'Inventory'),(3,'WalkOut'),
                     (16,'NpcTrade'),(17,'QuestCompleted'),(17,'QuestReward')]:
        require(any(v['method']==method for v in scenes[i]), f'scene {i}')
    require(all([v['method'] for v in scenes[i]]==['ScenarioMessage','return'] for i in (5,10,11)) and
            'IsBattleNpcTriggerOwner' in scenes[5][0]['condition'] and
            all([v['method'] for v in scenes[i]]==['return'] for i in (12,13,14,15)), 'warn only')
    hooks = lua['hooks']
    require([defs['ITEM0'],defs['ITEM1']]==[v['eventItemId'] for v in sheet['itemsUsed']]==[2001214,2001215],
            'items')
    use = hooks['IsEventItemUsable']['steps'][0]
    require(use['args']==[True] and use['condition'].endswith('== SEQ_1 and p2:GetBaseId() == ACTOR1 and p3 == ITEM0'),
            'medicine target')
    require([(v['sequence'],v['items'][0]['eventItemId'],v['items'][0]['var']) for v in doc['eventItemVars']]==
            [(0,2001214,'UI8BH'),(1,2001214,'UI8BH'),(3,2001215,'UI8BH'),(255,2001215,'UI8BH')], 'inventory')
    for seq,key,threshold in [(1,'ACTOR1',1),(3,'ACTOR2',2),(3,'ACTOR3',2)]:
        require(any(v['args']==[False] and f'== SEQ_{seq} and' in v.get('condition','') and
                    f'== {key} and {threshold} <= p1:GetQuestUI8AL' in v['condition']
                    for v in hooks['IsAcceptEvent']['steps']), 'repeat gate')
    for key in ('EVENTRANGE0','ENEMY0','ENEMY1','ENEMY2','ACTOR2','ACTOR3'):
        require(any(v['args']==[True] and '== SEQ_2 and' in v.get('condition','') and
                    v['condition'].endswith('== '+key) for v in hooks['IsAcceptEvent']['steps']), 'listener '+key)
    trade = hooks['getNpcTradeItemInfo']['steps'][0]
    require(trade['condition'].endswith('== SEQ_FINISH and p3 == ACTOR0') and
            trade['args'][0]['expr'].startswith('{1={1=ITEM1, 2=2,'), 'trade count')
    require(hooks['GetTodoArgs']['steps'][2]['args']==[0,0] and
            hooks['GetTodoArgs']['steps'][3]['args']==[{'expr':'p1:GetQuestUI8AL(p0:GetQuestId())'},2],
            'distinct bodies, not kill counter')
    actors = {1006614:4266613,1008683:4628572,1008684:4628578,1008685:4628579}
    layout = read('../npcs/138.json')
    require([defs[f'ACTOR{i}'] for i in range(4)]==list(actors), 'actors')
    wounded, = [v for v in sheet['scriptActors'] if v['id']==1008683]
    site, = wounded['placementCandidates']
    require((site['levelId'],site['territoryId'],site['levelType'])==(4628572,138,8), 'wounded Level')
    for st in steps.values():
        for npc in st['targetEnpc']:
            aid = npc['enpcBaseId']
            key = actors[aid]
            row, = [v for v in layout['npcs'] if v['enpcBaseId']==aid and v['instanceId']==key]
            if aid==1008683:
                require(dist(site['position'],row['position'])<.01, 'wounded layout')
                npc.update(territoryId=138,levelRow=key,position=row['position'],evidence='client-layout')
            require((npc['territoryId'],npc['levelRow'])==(138,key) and dist(npc['position'],row['position'])<.01,
                    'NPC placement')
    ring, = [v for v in read('range-triggers.json')['rows'] if v['questId']==66894]
    require((ring['seq'],ring['territory'],ring['levelRow'],ring['shape'],ring['serverEffect'])==
            (2,138,4628585,'cylinder','none') and defs['EVENTRANGE0']==4628585 and
            ring['centre']==[-450.853,-41.902,-238.767] and ring['matrix'][::5]==[3.684802,1.784049,3.684802,1.0],
            'ambush area')
    obj, = [v for v in layout['eobjs'] if v['eobjBaseId']==defs['EOBJECT0']==2003590 and v['instanceId']==4628584]
    require(dist(obj['position'],ring['centre'])<.01 and
            [v['levels'] for v in sheet['objectives']['todos']]==[[4628595],[4628601],[4628578,4628579],[4266613]],
            'map versus actual range')
    actors[2003590]=4628584
    group, = [v for v in read('spawn-groups-e25d.json')['groups'] if v['questId']==66894 and v['seq']==2]
    enemies = steps[2]['kills']
    require(len(enemies)==len(group['placements'])==3, 'three enemies')
    legacy = read('../spawns/138.json')['separate']['legacyQuest']
    for i,enemy in enumerate(enemies):
        key = 4628586+i
        event = enemy['eventEnemy']
        level = event['placement']
        point, = [v for v in group['placements'] if v['levelRow']==key]
        (g,p), = [(g,p) for g in legacy if g['layer']=='QST_GaiUse214' for p in g['points'] if p['instanceId']==key]
        require(defs[f'ENEMY{i}']==event['levelRow']==level['levelId']==key and
                (level['levelType'],level['territoryId'])==(9,138) and level['position']==point['position'] and
                level['object']==enemy['bnpcBaseId']==point['bnpcBaseId']==g['bnpcBase']['value']==2861+i and
                2677==enemy['bnpcNameId']==g['bnpcName']['id']['value'] and
                enemy['name']==g['bnpcName']['tcName']['value'] and
                dist(p['position'],level['position'])<.01 and p['level']==50, 'TC Level and legacy placement')
        enemy.update(seq=2,level=50,qty=1,qtySource='one distinct placement',todoIndex=1,
                     counter=None,nameEvidence='legacy_layout_candidate')
    steps[2].update(eventRange=ring,kills=[],targetEobj=[])
    require([v['enpcBaseId'] for v in steps[3]['targetEnpc']]==[1008684,1008685] and
            not steps[3]['interactions'] and [v['actor']['id'] for v in doc['noScene'] if v['sequence']==3]==
            [1008684,1008685], 'no invented collection scenes')
    expected = {0:[(1006614,[0,1])],1:[(1008683,[2]),(1008683,[3]),(1006614,[4])],
                2:[(2003590,[5]),(1008684,[10]),(1008685,[11])],3:[],255:[(1006614,[16,17])]}
    for seq,st in steps.items():
        if seq in (1,2,3):
            st['type']='station-proof'
        require([(v['actorId'],[p['scene'] for p in v['playPlan']]) for v in st['interactions']]==expected[seq],
                'scene alignment')
        for rule in st['interactions']:
            actor = rule['actorId']
            it, = [v for v in doc['interactions'] if v['sequence']==seq and v['actor']['id']==actor
                   and v['headScene']==rule['headScene']]
            require(rule['playPlan']==it['playPlan'] and
                    [v['scene'] for v in rule['playPlan']]==[v['scene'] for v in it['scenes']], 'scene match')
            rule['placement']=it['placement']=dict(territoryId=138,levelRow=actors[actor])
            it['stepType']=st['type']
            if seq in (1,2,3):
                rule['completesStep']=it['completesStep']=False
                it['nextSequenceOnComplete']=None
            if seq==255:
                after=rule['playPlan'][1]
                require(after['playAfter']==16 and after['when']['returnIndex']==0 and
                        after['when']['op']=='==' and after['when']['value']==1,'confirmation')
                for view in (rule,it):
                    item, = view['tradeItems']
                    require(view['handsOverItems'] and item['eventItemId']==2001215,'handover')
                    item['count']=2
    for it in doc['noScene']:
        if it['sequence'] in (1,2,3):
            it['stepType']='station-proof'
    q.update(sceneMapFile='trial/scenes/66894.json',gates=[],capabilities=[],sceneDispatch='inferred',
             trial=dict(switch='OF_SCOUTS',requires='OF_QUEST_TRIAL=66894',eventEnemies=enemies,
                        source='TC quest targets, hooks, spawn-groups-e25d, range-triggers and layouts',
                        contract=['Reject active 66893. Scene 2 opens inventory. Use 2001214 on 1008683 for scene 3.',
                                  'Range 4628585 and three distinct defeats. Scenes 5/10/11 never advance.',
                                  'Collect each body once without a scene. Trade 2001215 x2 before reward.'],
                        unverified=['Medicine use dispatch, scene 3 timing and warning ownership.',
                                    'Range height, nameplates and levels. Collection acknowledgement and trade UI.']))
    doc.update(override='Trial only. Independent proof for medicine, ambush and collection. Do not assign 12-15.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True)
    return {'trial/66894.json':q,'trial/scenes/66894.json':doc}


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
    print('PASS 66894: medicine, three placements, two bodies, handover. Live OPEN.')
