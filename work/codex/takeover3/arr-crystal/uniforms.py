"""Opt-in 66996. No arguments verifies the trial in memory."""
import argparse
import json
from math import dist
from pathlib import Path

QUESTS = Path(__file__).resolve().parents[4] / 'data/original-client/quests'


def read(name):
    return json.loads((QUESTS / name).read_bytes())


def require(ok, what):
    if not ok:
        raise ValueError('66996: ' + what)


def build():
    q, = [v for v in read('definitions-e25d.json')['quests'] if v['questId'] == 66996]
    doc = read('scenes/66996.json')
    lua = read('../../story/scenes/66996.json')
    sheet = read('../../story/msq/quests/66996.json')
    require(sheet['id']==lua['questId']==doc['questId']==66996 and q['level']==50 and
            q['requirements']['previous']==[66995] and
            [v['id'] for v in read('../../story/msq/quests/65588.json')['requirements']['previousQuests']]==[66996],
            'handoff')
    for rew in (q['rewards'],sheet['rewards']):
        require(rew['gil']==7000 and rew['expFactor']==20 and not rew['items'] and
                [(r['itemId'],r['count']) for r in rew['optionalItems']]==[(7320,1),(7330,1),(7340,1),(5825,2)],
                'reward options')
    scenes={r['scene']:r['steps'] for r in lua['scenes']}
    steps={s['seq']:s for s in q['steps']}
    require(list(steps)==doc['sequences']==[0,1,2,3,255] and steps[2]['type']=='deliver-item','route')
    for method,index in [('QuestOffer',0),('QuestAccepted',1),('QuestReward',40),('QuestCompleted',40)]:
        require([i for i,v in scenes.items() if any(s['method']==method for s in v)]==[index],method)
    unused={v['scene'] for v in doc['unusedScenes']}
    for i,ids in [(30,[539]),(39,[540]),(41,[543,544])]:
        require(i in unused and [cid for v in scenes[i] for cid in v.get('cutsceneIds',[])]==ids,'cutscene')
    defs={k:v.get('value') for k,v in lua['defines'].items()}
    item,=sheet['itemsUsed']
    require(item['eventItemId']==defs['ITEM0']==2001315 and item['name']=='群青色制服','uniform')
    hooks=lua['hooks']
    varsrow,=[v for v in read('quest-vars.json')['quests'] if v['questId']==66996]
    states={v['seq']:v for v in varsrow['seqs']}
    shared=states[2]
    require(shared['kind']=='shared' and shared['status']=='sheet-counted' and
            shared['todo']==[dict(index=1,var='UI8AL',max=8)] and
            hooks['GetTodoArgs']['steps'][2]['args']==[{'expr':'p1:GetQuestUI8AL(p0:GetQuestId())'},8],
            'city total')
    for seq,seed in [(1,None),(2,8)]:
        event,=states[seq]['items']
        getter=hooks['GetEventItems']['steps'][seq-1]
        require(getter['condition'].endswith(f'== SEQ_{seq}') and getter['args']==[
            {'define':'ITEM0'},{'expr':'p1:GetQuestUI8BH(p0:GetQuestId())'},False] and
            (event['eventItemId'],event['var'],event['seed'])==(2001315,'UI8BH',seed),'uniform balance')
    require(any('拿上' in s.get('text','') for s in scenes[2]),'handoff dialogue')
    mandate=sheet['objectives']['todos'][1]
    require(mandate['qty']==steps[2]['todos'][0]['qty']==8 and
            [v['id'] for v in mandate['targets']]==list(range(1009141,1009149)),'eight recipients')
    layouts={zone:read(f'../npcs/{zone}.json')['npcs'] for zone in (156,351)}
    keys=['RIOL','WILRED','LAURENTIUS','ALIANNE','AERGMHUS','EPHEMIE','YUYUHASE','ILBERD']
    singletons={0:(0,[0,1]),1:(1,[2]),3:(10,[29]),255:(11,[40])}
    for seq,st in steps.items():
        active=[r for r in st['interactions'] if r['completesStep']]
        require(len(active)==(8 if seq==2 else 1),'progress interactions')
        zone=156 if seq in (0,2) else 351
        for i,(rule,npc) in enumerate(zip(active,st['targetEnpc'],strict=True)):
            head=4+3*i
            actor,plan=(2+i,[head,head+1]) if seq==2 else singletons[seq]
            aid=defs[f'ACTOR{actor}']
            require(rule['actorId']==aid==npc['enpcBaseId'] and npc['territoryId']==zone,'npc')
            row,=[v for v in layouts[zone] if v['instanceId']==npc['levelRow'] and v['enpcBaseId']==aid]
            require(dist(row['position'],npc['position'])<.01,'placement')
            it,=[v for v in doc['interactions'] if v['sequence']==seq and v['actor']['id']==aid]
            require(it['completesStep'] and rule['playPlan']==it['playPlan'] and
                    [v['scene'] for v in rule['playPlan']]==[v['scene'] for v in it['scenes']]==plan,'scene sync')
            it['placement']=rule['placement']=dict(territoryId=zone,levelRow=npc['levelRow'])
            if seq!=2:
                continue
            require(aid==1009141+i and npc['levelRow']==4867622+i and head+2 in unused,'uniform slot')
            target=shared['targets'][i]
            require((target['id'],target['repeatScene'],target['tradeCount'],target['var'],target['threshold'])==
                    (aid,head+2,1,'UI8AL',8),'recipient counter')
            require(all({s['speakerKey'] for s in scenes[n] if s['method']=='Talk'}=={keys[i]}
                        for n in (head,head+1,head+2,31+i)),'speaker order')
            info=hooks['getNpcTradeItemInfo']['steps'][i]
            require(info['condition'].endswith(f'p3 == ACTOR{actor}') and 'p2 == SEQ_2 and' in info['condition']
                    and info['args'][0]['expr'].startswith('{1={1=ITEM0, 2=1, 3=false,'),'one event item')
            trade,=[s for s in scenes[head] if s['method']=='NpcTrade']
            ok,cancel=[s for s in scenes[head] if s['method']=='return']
            require(trade['args'][0]['define']=='NPC_TRADE_INVENTORY_MODE_EVENT' and trade['args'][-1]==1 and
                    ok['condition']==f"ret#{trade['id']} == 1" and ok['args']==[dict(result=trade['id'])] and
                    cancel['args']==[],'confirm or cancel')
            after=rule['playPlan'][1]
            guard=after['when']
            require(after['playAfter']==head and (guard['returnIndex'],guard['op'],guard['value'])==(0,'==',1),
                    'confirmation only')
            for r in (it,rule):
                slot,=r['tradeItems']
                require(r['handsOverItems'] and slot['eventItemId']==2001315,'trade')
                slot['count']=1
                r.update(confidence='join',repeatScene=head+2)
            it['basis']=['INFERRED actor order and speaker keys. Trade quantity from getNpcTradeItemInfo.']
    # Independent data model. Check every subset and every next trade, including duplicates and cancellation.
    for mask in range(256):
        for i,rule in enumerate(steps[2]['interactions'][:8]):
            bit=1<<(rule['actorId']-1009141)
            for result in (None,0,1):
                consumes=result==rule['playPlan'][1]['when']['value'] and not mask & bit
                remaining=8-mask.bit_count()-(rule['tradeItems'][0]['count'] if consumes else 0)
                expected=mask | (1<<i) if result==1 else mask
                require(remaining==8-expected.bit_count() and (remaining==0)==(expected==255),'balance')
    q.update(sceneMapFile='trial/scenes/66996.json',gates=[],capabilities=[],sceneDispatch='inferred',
             trial=dict(switch='OF_UNIFORMS',requires='OF_QUEST_TRIAL=66996',
                        source='TC quest objectives, getNpcTradeItemInfo, GetEventItems, quest-vars and NPC layout',
                        contract=['After Tataru scene 2, seed UI8BH=8. UI8AL counts confirmed distinct deliveries.',
                                  'uniformMask bit i identifies 1009141+i. No repeat consumption or cancel credit.'],
                        unverified=['Initial issue timing and recipient speaker joins inferred. Live inventory OPEN.',
                                    'Scenes 30, 39 and 41 not chained. Live reward transition OPEN.']))
    doc.update(override='Trial only. One ITEM0 per recipient. Trade confirms before the second scene.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True,stepsWithOrderDpOnly=[])
    return {'trial/66996.json':q,'trial/scenes/66996.json':doc}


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
    print('PASS 66996: eight unique trades, 6144 balance cases, reward choices. Live OPEN.')
