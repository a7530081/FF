"""Rebuild the opt-in 66255 trial from the local supply-list evidence."""
import argparse
from copy import deepcopy
import json
from pathlib import Path

QUESTS=Path(__file__).resolve().parents[4]/'data/original-client/quests'


def read(path):
    return json.loads((QUESTS/path).read_bytes())


def require(ok,label):
    if not ok:
        raise ValueError('supply: '+label)


def build():
    q=read('e27-gap-cap-1/66255.json')
    doc=read('scenes/66255.json')
    sheet=read('../../story/msq/quests/66255.json')
    script=read('../../story/scenes/66255.json')
    layout=read('../npcs/152.json')
    require(q['questId']==doc['questId']==script['questId']==sheet['id']==66255 and
            q['nativeId']==doc['nativeId']==script['nativeId']==sheet['nativeId'] and q['requirements']['previous']==[69394]
            and q['level']==21 and set(q['capabilities'])=={'eobj-interact','event-enemies','hand-over'},'identity')
    require([(s['seq'],s['type']) for s in q['steps']]==[(0,'accept'),(1,'talk'),(2,'talk'),(3,'kill'),(255,'report')],'steps')
    require(q['rewards']['gil']==1109 and [(i['itemId'],i['count']) for i in q['rewards']['optionalItems']]
            ==[(4552,3),(4555,3)],'reward')
    defs=script['defines']
    require([defs[k]['value'] for k in ('ACTOR0','ACTOR1','ACTOR2','ACTOR3','ACTOR4','EOBJECT0','EOBJECT1',
            'EVENTRANGE0','ITEM0')]==[1000580,1000585,1000277,1000553,1000545,2001918,2002280,4289786,2000578],'roles')
    scenes={s['scene']:s['steps'] for s in script['scenes']}
    require([next(x['speakerKey'] for x in scenes[i] if x.get('speakerKey')) for i in range(2,7)]==
            ['PELIXIA','NATHAXIO','MONNE','VICTOR','KOMUXIO'],'witness roles')
    require(scenes[7][0]['speakerKey']=='POP_MESSAGE' and 'IsBattleNpcOwner' in scenes[7][0]['condition'] and
            scenes[8][0]['speakerKey']=='ACCESS_MESSAGE' and
            scenes[8][0]['condition']==scenes[8][1]['condition']=='p1:GetQuestUI8AL(p0:GetQuestId()) < 4' and
            scenes[8][-1]['method']=='return' and not scenes[8][-1]['args'],'warning and access condition')
    require(any(x['method']=='NpcTrade' for x in scenes[12]) and
            any(x['method']=='QuestReward' for x in scenes[13]),'report scripts')
    require([(v['sequence'],i['eventItemId'],i['var']) for v in doc['eventItemVars'] for i in v['items']]==
            [(3,2000578,'UI8BH'),(255,2000578,'UI8BH')],'supply list')
    todos=sheet['objectives']['todos']
    require([t['levels'] for t in todos]==[[1146521,2360718,1146486,2339532],[1146516],[4289801],[1146516]] and
            todos[2]['levelDetails'][0]['levelType']==51 and q['steps'][1]['todos'][0]['counterMax']==4,'objectives')
    listeners=next(x for x in sheet['objectives']['sequences'] if x['seq']==3)['listeners']
    require([(l['id'],l['role']) for l in listeners if l['kind']=='EObj']==[(2001918,'area-target'),(2002280,'present')],
            'only the crate is a target')
    stage=q['steps'][3]
    rows=[4278151,4278153,4278162,4278167]
    require([defs['ENEMY'+str(i)]['value'] for i in range(4)]==rows and
            [(l['layoutInstanceId'],l['id']) for l in listeners if l['role']=='enemy']==[(n,1895+i) for i,n in enumerate(rows)]
            and len(stage['kills'])==4,'four event enemies')
    for i,kill in enumerate(stage['kills']):
        event=kill['eventEnemy']
        p=event['placement']
        require((event['levelRow'],kill['bnpcBaseId'],kill['bnpcNameId'])==(rows[i],1895+i,58+i) and
                (p['levelId'],p['levelType'],p['territoryId'],p['object'])==(rows[i],9,152,1895+i),'enemy binding')
    ring,=[r for r in read('range-triggers.json')['rows'] if r['questId']==66255]
    require((ring['levelRow'],ring['seq'],ring['territory'],ring['shape'],ring['eventType'],ring['serverEffect'])
            ==(4289786,3,152,'cylinder',10,'none') and ring['centre']==[-102.045,-7.236,259.894] and
            [ring['matrix'][k] for k in (0,5,10)]==[5.815668,1.3,5.815668],'trigger cylinder')
    require([obj['eobjId'] for obj in stage['targetEobj']]==[2001918,2002280],'crate and neighbour')
    for obj,site in zip(stage['targetEobj'],(4268643,4289810)):
        placed,=[p for p in layout['eobjs'] if p['eobjBaseId']==obj['eobjId'] and p['instanceId']==site]
        require(placed['layer']=='QST_GaiUsa105','supply layer')
        obj.update(territoryId=152,levelRow=site,layoutInstanceId=site,position=placed['position'],
                   yaw=placed['yaw'],layer=placed['layer'],evidence='client-layout')
    q.pop('e27gc1')
    q.update(sceneMapFile='trial/scenes/66255.json',sceneDispatch='inferred',gates=[],capabilities=[],
             trial=dict(switch='OF_QUEST_TRIAL',source='TC objectives, zone 152 layouts, range matrix and decoded scenes',
                        eventEnemies=stage['kills'],unverified=['Enemy nameplates and range timing',
                        'Warning 7 and access 8 attributed to the crate','Supply list recovery and handover']))
    stage.update(type='station-proof',kills=[])
    # Only the crate can award the list. Keep the adjacent present-only layout for the host contract.
    a,b=stage['interactions']
    require((a['actorId'],a['headScene'],b['actorId'],b['headScene'])==(2001918,7,2002280,8),'object alignment')
    b.update(actorId=a['actorId'],actorName=a['actorName'])
    byhead={it['headScene']:it for it in doc['interactions']}
    byhead[8]['actor']=deepcopy(byhead[7]['actor'])
    for n in (7,8):
        byhead[n].update(stepType='station-proof',basis=['Range warning and access guarded by UI8AL < 4. Only EOBJECT0 is a target.'])
    require(byhead[15]['sequence']==255 and all(x['method']=='return' for x in scenes[15]),'unused listener')
    doc['interactions'].remove(byhead[15])
    doc['unusedScenes'].append(dict(scene=15,role='empty-handler'))
    report=q['steps'][-1]
    report.update(targetEobj=[],interactions=[it for it in report['interactions'] if it['headScene']==12])
    sites={1000580:1146516,1000585:1146521,1000277:2360718,1000553:1146486,1000545:2339532,2001918:4268643}
    for step in q['steps']:
        for npc in step['targetEnpc']:
            site=sites[npc['enpcBaseId']]
            placed,=[p for p in layout['npcs'] if p['instanceId']==site and p['enpcBaseId']==npc['enpcBaseId']]
            require(npc['levelRow']==site and npc['territoryId']==152 and
                    max(abs(a-b) for a,b in zip(placed['position'],npc['position']))<.01,'NPC')
        for rule in step['interactions']:
            it=byhead[rule['headScene']]
            actor=rule['actorId']
            require(it['sequence']==step['seq'] and it['actor']['id']==actor and
                    it['playPlan']==rule['playPlan'] and [x['scene'] for x in it['playPlan']]==[x['scene'] for x in it['scenes']],
                    'scene plan')
            for row in (it,rule):
                row['placement']=dict(territoryId=152,levelRow=sites[actor])
                if step['seq']==3:
                    row['confidence']='inferred-script-role'
                if step['seq']==255:
                    trade,=row['tradeItems']
                    require(row['handsOverItems'] and trade['eventItemId']==2000578 and
                            [p['scene'] for p in row['playPlan']]==[12,13] and row['playPlan'][1]['when']['value']==1,'report')
                    trade['count']=1
    require([(it['actor']['id'],it['headScene']) for it in doc['interactions']]==
            [(1000580,0),(1000585,2),(1000277,3),(1000553,4),(1000545,5),(1000580,6),
             (2001918,7),(2001918,8),(1000580,12)],'route')
    doc.update(override='Trial. Access message 8 requires fewer than four defeats. Only server recovery can grant the item.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True)
    return {'trial/66255.json':q,'trial/scenes/66255.json':doc}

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
    print('PASS 66255: four witnesses, range 4289786, four enemies, crate 4268643, report 2000578')
