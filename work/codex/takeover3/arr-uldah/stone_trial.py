"""Generate the optional 66039 search, ambush and trade route from local evidence."""
import argparse
import json
from pathlib import Path

QUESTS = Path(__file__).resolve().parents[4] / 'data/original-client/quests'
SITES = [(2001368,3951891,3952090,2), (2001369,3951893,3952281,5), (2001735,4161181,3952286,8)]


def read(path):
    return json.loads((QUESTS/path).read_bytes())


def require(ok, msg):
    if not ok:
        raise ValueError('66039: '+msg)


def build():
    q = read('e27-gap-data-3/66039.json')
    sheet = read('../../story/msq/quests/66039.json')
    script = read('../../story/scenes/66039.json')
    doc = read('scenes/66039.json')
    require(q['questId']==sheet['id']==doc['questId']==66039 and q['requirements']['previous']==[65864]
            and [(s['seq'],s['type']) for s in q['steps']]==[(0,'accept'),(1,'kill'),(255,'report')], 'route')
    require(all((q[k]['enpcBaseId'],q[k]['levelRow'],q[k]['territoryId'])==(1002061,3629834,140)
                for k in ('issuer','receiver')), 'issuer / receiver')
    scenes = {x['scene']:x['steps'] for x in script['scenes']}
    hooks = script['hooks']
    todo = sheet['objectives']['todos'][0]
    step = q['steps'][1]
    count = hooks['GetTodoArgs']['steps'][1]['args']
    trade = hooks['GetNpcTradeItemInfo']['steps'][0]
    require(todo['qty']==step['todos'][0]['qty']==2 and count==[{'expr':'p1:GetQuestUI8AH(p0:GetQuestId())'},3]
            and sheet['itemsUsed'][0]['eventItemId']==2000369 and 'SEQ_FINISH' in trade['condition']
            and 'ACTOR0' in trade['condition'] and '1=ITEM0, 2=3,' in trade['args'][0]['expr'], 'counter / trade')
    require([x['args'][1]['expr'] for x in hooks['GetEventItems']['steps'][:2]]==
            [f'p1:GetQuestUI8{v}(p0:GetQuestId())' for v in ('CH','BH')], 'item counters')
    expected = [(0,1002061,0),*((1,obj,head) for obj,_,_,head in SITES),(255,1002061,10)]
    require(expected==[(i['sequence'],i['actor']['id'],i['headScene']) for i in doc['interactions']]==
            [(s['seq'],i['actorId'],i['headScene']) for s in q['steps'] for i in s['interactions']], 'scene alignment')
    for i in (q['steps'][2]['interactions'][0],doc['interactions'][-1]):
        require(i['handsOverItems'] and i['tradeItems'][0]['eventItemId']==2000369 and len(i['tradeItems'])==1
                and [p['scene'] for p in i['playPlan']]==[10,11] and i['playPlan'][1]['when']['value']==1
                and all(any(s['method']==method for s in scenes[n]) for n,method in [(10,'NpcTrade'),(11,'QuestReward')]),
                'confirmation before reward')
        i['tradeItems'][0]['count']=3

    mobs = read('../spawns/140.json')['separate']['levelSheet']
    sites = read('../npcs/140.json')['eobjs']
    listeners = hooks['IsAcceptEvent']['steps']
    require(len(step['kills'])==len(step['targetEobj'])==len(sheet['enemies'])==3, 'three encounters')
    for n,(obj,site,level,head) in enumerate(SITES):
        marker = todo['levelDetails'][n]
        item,enemy = todo['targets'][2*n:2*n+2]
        anchor = step['targetEobj'][n]
        interaction = doc['interactions'][n+1]
        require((marker['object'],marker['levelId'],marker['territoryId'])==
                (anchor['eobjId'],anchor['levelRow'],anchor['territoryId'])==(obj,site,140)
                and item['id']==obj and enemy['layoutInstanceId']==level and enemy['id']==187
                and interaction['actor']['listenerRow']==2*n and not interaction['completesStep']
                and listeners[2*n]['condition'].endswith(f'p3 == EOBJECT{n}')
                and listeners[2*n+1]['condition'].endswith(f'p4 == ENEMY{n}')
                and [s['method'] for s in scenes[head]]==['ScenarioMessage','return'], 'paired listeners')
        point, = [p for p in sites if (p['eobjBaseId'],p['instanceId'])==(obj,site)]
        require(max(abs(x-y) for x,y in zip(point['position'],marker['position'],strict=True))<=.001, 'site coordinates')
        anchor.update(layoutInstanceId=site,position=point['position'],yaw=point['yaw'],layer=point['layer'])
        binding = sheet['enemies'][n]
        row, = [m for m in mobs if m['levelRowId']==level]
        twin = row['legacyTwin']
        require((binding['instruction'],binding['layoutInstanceId'],binding['territory'])==(f'ENEMY{n}',level,140)
                and twin['instanceId']==level and twin['baseEqual'] and twin['distanceM']<=.002
                and twin['groupKey']==point['layer']==binding['layer']=='QST_SUBWIL_095'
                and row['bnpcBase']['value']==binding['bnpcBaseId']==187
                and twin['bnpcNameId']==binding['bnpcNameId']==901, 'enemy placement')
        placement = dict(levelId=level,territoryId=140,mapId=row['mapId'],position=row['position'],
                         yaw=row['yaw'],radius=row['radius'],levelType=9,object=187,eventId=row['eventIdRaw'])
        # The gap candidate repeated the first row. Preserve the three distinct Level placements.
        step['kills'][n].update(bnpcNameId=901,bnpcBaseId=187,qty=1,counter=None,layoutLevelRows=[level],
            qtySource='one credit per distinct ambush',eventEnemy=dict(levelRow=level,placement=placement,
                evidence='TC Level and alternating listeners. Name inferred from same-instance legacy twin.'))
    step['todos'][0].update(qty=3,counter='UI8AH',counterMax=3)
    q.pop('e27')
    q.pop('gates',None)
    q.update(sceneMapFile='trial/scenes/66039.json', capabilities=['event-enemies','eobj-interact','hand-over'],
             trial=dict(switch='OF_QUEST_TRIAL',source='e27-gap-data-3, local Level, listeners and scene hooks',
                        order='INFERRED',stoneItem=2000369,
                        countBasis='Sheet qty 2 conflicts with GetTodoArgs max 3 and final ITEM0 x3. Use three.',
                        recovery='Adapted automatic recovery after each corresponding enemy dies.',
                        unverified=['enemy nameplate','recovery timing','scene replies']))
    doc['override']=dict(trial=True,stoneItem=2000369,source='GetNpcTradeItemInfo ITEM0 x3')
    return [('trial/66039.json',q),('trial/scenes/66039.json',doc)]


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    check = parser.parse_args().check
    for name,obj in build():
        path = QUESTS/name
        text = json.dumps(obj,ensure_ascii=False,indent=1)+'\n'
        if check:
            require(path.read_text(encoding='utf-8')==text,'stale '+name)
        else:
            path.write_bytes(text.encode())
    print('PASS 66039 three 187/901 site pairs, AH max 3, report 10 -> 11')
