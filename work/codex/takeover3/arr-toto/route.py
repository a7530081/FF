"""Rebuild the opt-in 66050 trial from the local Toto-Rak evidence."""
import argparse
from math import dist
import json
from pathlib import Path

QUESTS=Path(__file__).resolve().parents[4]/'data/original-client/quests'


def read(path):
    return json.loads((QUESTS/path).read_bytes())


def require(ok,label):
    if not ok:
        raise ValueError('toto: '+label)


def handoff():
    q,=[q for q in read('playable.json')['quests'] if q['questId']==66279]
    script=read('../../story/scenes/66279.json')
    require(q['requirements']['previous']==[66050] and q['level']==24 and q['rewards']['gil']==1201 and
            [(r['itemId'],r['count']) for r in q['rewards']['optionalItems']]==[(3804,1),(3802,1),(3806,1),(5825,1)],
            '66279 requirements and rewards')
    for seq,zone,actor,site,chain in [(0,153,1000590,1146551,[0,1]),(255,152,1000576,1146512,[2,3])]:
        step,=[s for s in q['steps'] if s['seq']==seq]
        target,=step['targetEnpc']
        rule,=step['interactions']
        require((target['territoryId'],target['enpcBaseId'],target['levelRow'])==(zone,actor,site) and
                rule['actorId']==actor and [r['scene'] for r in rule['playPlan']]==chain,'66279 route')
    trade,=[row for row in script['hooks']['GetNpcTradeItemInfo']['steps'] if row['args']]
    require(script['defines']['ITEM0']['value']==2000595 and trade['args']==[
            dict(expr='{1={1=ITEM0, 2=1, 3=false, 4=0, 5=0, 6=0, 7=0, 8=0}}[p1]')] and
            {r['eventItemId'] for r in rule['tradeItems']}=={2000595} and
            rule['playPlan'][1]['when']['value']==1,'66279 single item')


def build():
    handoff()
    q=read('e27-gap-order-3/66050.json')['definition']
    sheet=read('../../story/msq/quests/66050.json')
    script=read('../../story/scenes/66050.json')
    doc=read('scenes/66050.json')
    layout=read('../npcs/153.json')
    require(q['questId']==doc['questId']==sheet['id']==script['questId']==66050 and
            q['requirements']['previous']==[69398] and q['level']==24,'identity')
    for rewards in (q['rewards'],sheet['rewards']):
        require(rewards['gil']==3032 and not rewards['items'] and
                [(r['itemId'],r['count']) for r in rewards['optionalItems']]==[(3057,1),(3060,1),(3062,1),(5825,1)],'reward')
    duty,=q['instances']
    require((duty['cfcId'],duty['territoryId'],duty['levelRequired'])==(1,1039,24) and
            [script['defines'][k]['value'] for k in ('ACTOR0','ACTOR1','TERRITORYTYPE0','INSTANCEDUNGEON0')]==
            [1000590,1000393,153,1],'duty')
    scenes={s['scene']:s['steps'] for s in script['scenes']}
    require(any(s['method']=='LogMessageContentOpen' and s['args']==[dict(define='INSTANCEDUNGEON0')]
                for s in scenes[2]) and all(s['method']!='LogMessageContentOpen' for s in scenes[3]),'unlock')
    require([s['cutsceneIds'][0] for s in scenes[4] if s['method']=='PlayCutScene']==[240,241,373] and
            {'QuestReward','QuestCompleted'}.issubset({r['method'] for r in scenes[5]}),'post duty')
    listener,=[r for r in sheet['objectives']['sequences'] if r['seq']==3]
    row,=listener['listeners']
    require((row['id'],row['role'])==(5020000,'content-result') and any(
            '== SEQ_3 and p3 == BASE_ID_TERRITORY_TYPE and p2 == OBJ_KIND_PC and p0:GetCurrentTerritoryType() == TERRITORYTYPE0'
            in s.get('condition','') and s['args']==[True] for s in script['hooks']['IsAcceptEvent']['steps']),'territory hook')
    require([(s['seq'],s['type'],s.get('dutyClearCfcId',0)) for s in q['steps']]==[
            (0,'accept',0),(1,'talk',0),(2,'instance-entry',1),(3,'instance-entry',0),(255,'report',0)],'one clear')
    q['steps'][3].update(type='station-proof',arrivalTerritory=153)
    for seq,actor,site,chain in [(0,1000590,1146551,[0,1]),(1,1000393,1506869,[2]),(2,1000393,1506869,[3]),
                                 (3,5020000,None,[4]),(255,1000590,1146551,[5])]:
        step,=[s for s in q['steps'] if s['seq']==seq]
        rule,=step['interactions']
        it,=[r for r in doc['interactions'] if r['sequence']==seq]
        require(rule['actorId']==it['actor']['id']==actor and rule['playPlan']==it['playPlan'] and
                [s['scene'] for s in it['playPlan']]==chain==[s['scene'] for s in it['scenes']],'scene chain')
        it.update(stepType=step['type'],confidence=rule['confidence'])
        if seq==3:
            require(rule['hasCutscene'] and [r['id'] for r in it['scenes'][0]['cutscenes']]==[240,241,373] and
                    not rule['completesStep'] and [s['scene'] for s in step['scenes']]==[4],'arrival')
            it.update(arrivalTerritory=153,basis=['IsAcceptEvent + TERRITORYTYPE0. Host confirms entire scene 4.'])
            continue
        placed,=[r for r in layout['npcs'] if r['enpcBaseId']==actor and r['instanceId']==site]
        require(any(h.get('questId')==66050 for h in placed['handlers']),'NPC handler')
        if seq!=2:
            npc,=step['targetEnpc']
            require((npc['enpcBaseId'],npc['territoryId'],npc['levelRow'])==(actor,153,site) and
                    dist(npc['position'],placed['position'])<.01,'NPC')
        else:
            require(not rule['completesStep'],'repeat talk cannot clear')
        rule['placement']=it['placement']=dict(territoryId=153,levelRow=site)
    q.update(sceneMapFile='trial/scenes/66050.json',gates=[],capabilities=[],trial=dict(
        switch='OF_DUTY_TOTO_TRIAL',requires='OF_QUEST_TRIAL=66050',source='e27-gap-order-3, TC events and NPC layout',
        unverified=['Guide timing','Automatic scene 4 on return and full completion response']))
    doc.update(override='Trial. CFC 1 clear at sequence 2 only. Sequence 3 waits for scene 4 in territory 153.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True)
    return {'trial/66050.json':q,'trial/scenes/66050.json':doc}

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
    print('PASS 66050 unlock, CFC 1, return 153, scene 4, report and 66279. Live OPEN.')
