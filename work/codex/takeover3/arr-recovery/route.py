"""Rebuild opt-in 66154. Three distinct NPC recoveries, not a kill count."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
QUESTS = ROOT / 'data/original-client/quests'


def read(name):
    return json.loads((QUESTS/name).read_bytes())


def require(ok, reason):
    if not ok:
        raise ValueError('66154: '+reason)


def build():
    q = read('e27-gap-cap-4/66154.json')
    doc = read('scenes/66154.json')
    sheet = read('../../story/msq/quests/66154.json')
    script = read('../../story/scenes/66154.json')
    require(q['questId']==doc['questId']==sheet['id']==script['questId']==66154 and
            q['nativeId']==sheet['nativeId']==script['nativeId']=='SubWil110_00618' and
            q['level']==17 and q['requirements']['previous']==[66046],'identity')
    require([(s['seq'],s['type']) for s in q['steps']]==[(0,'accept'),(1,'kill'),(255,'report')],'source')
    first,step,last = q['steps']
    goal,report = sheet['objectives']['todos']
    require(goal['completesSeq']==1 and goal['qty']==3 and goal['levels']==[3975203]*3 and
            all((x['territoryId'],x['levelType'],x['object'])==(145,51,0) for x in goal['levelDetails']) and
            report['completesSeq']==255 and report['levels']==[3967311],'search area, not a placement')
    require([x['id'] for x in goal['targets'] if x['role']=='area-target']==[1003942,1003943,1003944] and
            [(x['id'],x['layoutInstanceId']) for x in goal['targets'] if x['role']=='enemy']==[(166,4100865),(166,4100866)],'targets')
    defs = script['defines']
    hooks = script['hooks']
    require(defs['ITEM0']['value']==2000399 and '1=ITEM0, 2=3,' in hooks['getNpcTradeItemInfo']['steps'][0]['args'][0]['expr'] and
            [x['args'] for x in hooks['GetEventItems']['steps'][:2]]==[
                [{'define':'ITEM0'},{'expr':'p1:GetQuestUI8'+key+'(p0:GetQuestId())'},False] for key in ('CH','BH')] and
            hooks['GetTodoArgs']['steps'][1]['args']==[{'expr':'p1:GetQuestUI8AH(p0:GetQuestId())'},3],'items and counters')
    scenes = {s['scene']:[x['method'] for x in s['steps']] for s in script['scenes']}
    require(all(method in scenes[i] for i,method in [(0,'QuestOffer'),(1,'QuestAccepted'),(19,'NpcTrade'),
                                                     (20,'QuestReward'),(20,'QuestCompleted')]),'conversation')
    require(defs['ACTOR0']['value']==1003929,'issuer')
    for obj,chain in ((first,[0,1]),(last,[19,20])):
        require([(p['enpcBaseId'],p['territoryId'],p['levelRow']) for p in obj['targetEnpc']]==[(1003929,145,3967311)],'desk')
        it, = [x for x in doc['interactions'] if x['sequence']==obj['seq'] and x['actor']['id']==1003929]
        rule, = [x for x in obj['interactions'] if x['actorId']==1003929]
        require([x['scene'] for x in it['scenes']]==[x['scene'] for x in it['playPlan']]==chain and
                it['playPlan']==rule['playPlan'] and it['completesStep'] and rule['completesStep'],'desk scenes')
        it['placement']=rule['placement']=dict(territoryId=145,levelRow=3967311)
        if obj is last:
            require(it['playPlan'][1]['when']['value']==1,'confirmation')
            for interaction in (it,rule):
                item, = interaction['tradeItems']
                require(item['eventItemId']==2000399 and item['define']=='ITEM0','trade')
                item['count']=3
    npcs = read('../npcs/145.json')['npcs']
    require(len(step['targetEnpc'])==3,'site count')
    for i,target in enumerate(step['targetEnpc']):
        npc,site = 1003942+i,3975199+i
        row, = [x for x in npcs if x['instanceId']==site]
        require(defs['ACTOR'+str(i+1)]['value']==target['enpcBaseId']==row['enpcBaseId']==npc and
                66154 in row['spawn']['questIds'] and any(h.get('questId')==66154 for h in row['handlers']),'site '+str(site))
        target.update(territoryId=145,levelRow=site,position=row['position'],evidence='npcs/145.json instance + quest handler')
    # No Lua dialogue is mapped to a corpse. Do not grant progress from scenery.
    for it in doc['interactions']:
        if it['actor']['id']!=1003929:
            require(not it['completesStep'],'ambient credit')
        if it['sequence']==1:
            it['stepType']='station-proof'
    for it in doc['noScene']:
        if it['sequence']==1:
            it['stepType']='station-proof'
    # The gap lane duplicates 4100865. Join each sheet instruction to a unique local Level and legacy twin.
    layout = read('../spawns/145.json')['separate']
    group, = [x for x in layout['legacyQuest'] if x['layer']=='QST_SUBWIL_110' and x['bnpcBase']['value']==166]
    enemies=[]
    for i,site in enumerate([4100865,4100866]):
        row, = [x for x in layout['levelSheet'] if x['levelRowId']==site]
        point, = [x for x in group['points'] if x['instanceId']==site]
        twin = row['legacyTwin']
        require(defs['ENEMY'+str(i)]['value']==twin['instanceId']==site and row['bnpcBase']['value']==166 and
                twin['baseEqual'] and twin['distanceM']<=.002 and twin['bnpcNameId']==group['bnpcName']['id']['value']==1177 and
                point['level']==12,'enemy '+str(site))
        enemies.append(dict(levelRow=site,territoryId=145,bnpcBaseId=166,bnpcNameId=1177,position=row['position'],
                            yaw=row['yaw'],level=point['level'],nameEvidence='legacyTwin + TC Level, nameplate OPEN'))
    step.update(type='station-proof',kills=[])
    for key in ['e27','status','registrable','missingCapabilities','gates']:
        q.pop(key)
    q.update(capabilities=[],sceneMapFile='trial/scenes/66154.json',trial=dict(switch='OF_QUEST_TRIAL',
        source='TC recovery targets + NPC quest handlers + Lua item counts', eventEnemies=enemies,
        unverified=['corpse interaction timing','enemy trigger and nameplates','native trade and reward']))
    return [('trial/66154.json',q),('trial/scenes/66154.json',doc)]


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    check=parser.parse_args().check
    for name,obj in build():
        path=QUESTS/name
        text=json.dumps(obj,ensure_ascii=False,indent=1)+'\n'
        if check:
            require(path.read_text(encoding='utf-8')==text,'stale '+name)
        else:
            path.write_bytes(text.encode())
    print('PASS 66154: three NPC placements, two distinct enemy rows, NPC trade x3')
