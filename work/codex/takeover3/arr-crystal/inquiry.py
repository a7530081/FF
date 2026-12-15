"""Opt-in 66883. No arguments verifies the trial in memory."""
import argparse
import json
from math import dist
from pathlib import Path

QUESTS = Path(__file__).resolve().parents[4] / 'data/original-client/quests'


def read(name):
    return json.loads((QUESTS / name).read_bytes())


def require(ok, what):
    if not ok:
        raise ValueError('66883: ' + what)


def build():
    q, = [v for v in read('definitions-e25d.json')['quests'] if v['questId'] == 66883]
    doc = read('scenes/66883.json')
    lua = read('../../story/scenes/66883.json')
    sheet = read('../../story/msq/quests/66883.json')
    require(sheet['id']==lua['questId']==doc['questId']==66883 and q['level']==50 and
            q['requirements']['categoryId']==142 and q['requirements']['previous']==[66882] and
            [v['id'] for v in read('../../story/msq/quests/69416.json')['requirements']['previousQuests']]==[66883],
            'handoff')
    for rew in (q['rewards'],sheet['rewards']):
        require(rew['gil']==0 and rew['expFactor']==20 and not rew['items'] and
                [(r['itemId'],r['count']) for r in rew['optionalItems']]==[(5736,3),(5766,3),(5750,3),(5824,3)],
                'choice')
    defs = {k:v.get('value') for k,v in lua['defines'].items()}
    scenes = {r['scene']:r['steps'] for r in lua['scenes']}
    steps = {s['seq']:s for s in q['steps']}
    require(list(steps)==doc['sequences']==[0,1,2,3,4,5,6,7,8,255], 'steps')
    require([v['levels'] for v in sheet['objectives']['todos']]==
            [[4620866],[4663960],[4620867],[4620898],[3146810],[3642870],[3642872],[3146810],[4620898],[4620632]],
            'todo sites')
    for i,method in [(0,'QuestOffer'),(1,'QuestAccepted'),(4,'LoadMovePosition'),(20,'NpcTrade'),
                     (22,'NpcTrade'),(37,'QuestCompleted'),(37,'QuestReward')]:
        require(any(v['method']==method for v in scenes[i]),f'scene {i}')
    for i,speaker in [(4,'YUGIRI'),(4,'BARTHOLOMEW'),(16,'MOMODI'),(31,'YUGIRI'),(32,'ALPHINAUD'),(35,'RAUBAHN')]:
        require(any(v.get('speakerKey')==speaker for v in scenes[i]),'speaker')
    for i,clip in [(9,461),(36,462)]:
        require([c for v in scenes[i] for c in v.get('cutsceneIds',[])]==[clip],'cutscene')
    clip = read('../../story/cutscenes/461.json')
    require(66883 in clip['playedByQuests'] and clip['level']==['ffxiv/wil_w1/twn/w1t1/level/w1t1'] and
            {'ALPHINAUD','YUGIRI'} <= {v.get('token') for v in clip['lines']},'Quicksand dialogue')
    hooks = lua['hooks']['IsAcceptEvent']['steps']
    for seq,key,var in [(1,'ACTOR1','AL'),(2,'EVENTRANGE0','AL'),(3,'ACTOR6','AL'),(4,'ACTOR10','AL'),
                        (5,'ACTOR13','AL'),(6,'ACTOR14','BH'),(6,'ACTOR15','AL'),(7,'ACTOR13','AL'),(8,'ACTOR10','AL')]:
        require(any(v['args']==[False] and f'== SEQ_{seq} and' in v.get('condition','') and
                    f'== {key} and 1 <= p1:GetQuestUI8{var}' in v['condition'] for v in hooks), 'repeat gate')
    ring, = [v for v in read('range-triggers.json')['rows'] if v['questId']==66883]
    require((ring['seq'],ring['territory'],ring['levelRow'],ring['shape'],ring['layer'])==
            (2,131,4663959,'box','QST_GaiUse203') and defs['EVENTRANGE0']==4663959 and
            (ring['counter'],ring['threshold'],ring['serverEffect'])==('UI8AL',1,'set-counter') and
            ring['centre']==[-22.458,39.927,84.011] and dist(ring['centre'],ring['matrix'][12:15])<.01 and
            ring['matrix'][:12]==[7.727406,0.,2.070552,0.,0.,6.,0.,0.,-1.552914,0.,5.795555,0.],
            'rotated box')
    require(steps[2]['type']=='enter-area' and steps[2]['areaRows'][0]['rows'][0]['levelId']==4663960 and
            any(v['headScene']==4 and v['actorId']==1008602 for v in steps[2]['interactions']), 'trigger vs map')
    steps[2]['eventRange']=ring
    actors = {}
    for zone in (130,131,140):
        for row in read(f'../npcs/{zone}.json')['npcs']:
            aid = row['enpcBaseId']
            if aid in {defs[f'ACTOR{i}'] for i in range(22)}:
                require(aid not in actors, 'unique actor')
                actors[aid] = (zone,row['instanceId'],row['position'])
    require(len(actors)==22,'all actors')
    require(actors[1008602][:2]==(131,4620630),'arrival actor')
    for st in steps.values():
        for npc in st['targetEnpc']:
            zone,key,pos = actors[npc['enpcBaseId']]
            require((npc['territoryId'],npc['levelRow'])==(zone,key) and dist(npc['position'],pos)<.01,'NPC')
    vars_q, = [v for v in read('quest-vars.json')['quests'] if v['questId']==66883]
    delivery, = [v for v in vars_q['seqs'] if v['seq']==6]
    require(steps[6]['type']=='deliver-item' and delivery['kind']=='per-target' and
            [(v['id'],v['var']) for v in delivery['targets']]==[(1001966,'UI8BH'),(1001968,'UI8AL')] and
            [(v['eventItemId'],v['var'],v['seed']) for v in delivery['items']]==
            [(2001202,'UI8BL',1),(2001203,'UI8CH',1)],'trade variables')
    slots = lua['hooks']['GetEventItems']['steps'][1]
    require(slots['condition'].endswith('== SEQ_6') and
            slots['args']==[{'define':'ITEM0'},{'expr':'p1:GetQuestUI8BL(p0:GetQuestId())'},False,
                            {'define':'ITEM1'},{'expr':'p1:GetQuestUI8CH(p0:GetQuestId())'},False],'item slots')
    trades = {1001966:('ACTOR14','ITEM0',2001202),1001968:('ACTOR15','ITEM1',2001203)}
    for actor,(key,item,iid) in trades.items():
        require(defs[key]==actor and defs[item]==iid and
                any(v.get('condition','').endswith('== SEQ_6 and p3 == '+key) and
                    v['args'][0]['expr'].startswith('{1={1='+item+', 2=1,')
                    for v in lua['hooks']['getNpcTradeItemInfo']['steps']), 'recipient')
    # The order alignment binds Raubahn and a council cutscene to two bystanders.
    # Keep those scenes unassigned until their actual trigger is observed.
    require([(v['actorId'],v['headScene']) for v in steps[8]['interactions']]==
            [(1008608,31),(1008609,35),(1008610,36)],'ambient alignment')
    steps[8]['interactions']=[steps[8]['interactions'][0]]
    doc['interactions']=[v for v in doc['interactions'] if v['headScene'] not in (35,36)]
    doc['unusedScenes'].extend([dict(scene=35,role='talk'),dict(scene=36,role='cutscene')])
    expected = {0:[(1008597,[0,1])],1:[(1008600,[2])],2:[],3:[(1008604,[9])],4:[(1008608,[13])],
                5:[(1001353,[16])],6:[(1001966,[20,21]),(1001968,[22,23])],
                7:[(1001353,[27])],8:[(1008608,[31])],255:[(1008616,[37])]}
    for seq,st in steps.items():
        for rule in st['interactions']:
            actor = rule['actorId']
            it, = [v for v in doc['interactions'] if v['sequence']==seq and v['actor']['id']==actor]
            require(rule['playPlan']==it['playPlan'] and rule['completesStep']==it['completesStep'] and
                    [v['scene'] for v in rule['playPlan']]==[v['scene'] for v in it['scenes']], 'scene match')
            zone,key,_ = actors[actor]
            rule['placement']=it['placement']=dict(territoryId=zone,levelRow=key)
            if seq==6 and actor in trades:
                _,item,iid = trades[actor]
                first,second=rule['playPlan']
                when=second['when']
                require(rule['handsOverItems'] and it['handsOverItems'] and second['playAfter']==first['scene'] and
                        (when['returnIndex'],when['op'],when['value'])==(0,'==',1),'trade confirmation')
                for view in (rule,it):
                    selected, = [v for v in view['tradeItems'] if v['define']==item and v['eventItemId']==iid]
                    view['tradeItems']=[dict(selected,count=1)]
        require([(v['actorId'],[p['scene'] for p in v['playPlan']]) for v in st['interactions']
                 if v['completesStep']]==expected[seq], 'progress anchors')
    q.update(sceneMapFile='trial/scenes/66883.json',gates=[],capabilities=[],sceneDispatch='inferred',
             trial=dict(switch='OF_INQUIRY',requires='OF_QUEST_TRIAL=66883',
                        source='definitions-e25d, TC quest hooks, quest-vars, range-triggers and NPC layouts',
                        contract=['Seq 2 box 4663959, not map marker 4663960. Scene 4 by arrival.',
                                  'Require OF_QUEST_VARS=1 and both confirmed per-recipient deliveries.'],
                        unverified=['Scene 4 dispatch timing, area fade, inferred scene 9 at the Quicksand.',
                                    'Scenes 32, 35 and 36 remain unassigned pending live confirmation.',
                                    'Inventory seed timing and original client reward choice.']))
    doc.update(override='Trial only. Reserve 32/35/36. Require both trades and host-confirmed range entry.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True)
    return {'trial/66883.json':q,'trial/scenes/66883.json':doc}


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
    print('PASS 66883: box, 22 actors, individual trades and rewards. Live OPEN.')
