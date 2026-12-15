"""Rebuild the opt-in 66274 forest survey trial from local evidence."""
import argparse
import json
from math import dist
from pathlib import Path

QUESTS=Path(__file__).resolve().parents[4]/'data/original-client/quests'


def read(rel):
    return json.loads((QUESTS/rel).read_bytes())


def require(ok,label):
    if not ok:
        raise ValueError('survey: '+label)


def rewards(q,sheet,items,choices):
    for row in (q['rewards'],sheet['rewards']):
        require(row['gil']==0 and [(r['itemId'],r['count']) for r in row['items']]==items and
                [(r['itemId'],r['count']) for r in row['optionalItems']]==choices,'reward '+str(q['questId']))


def build():
    q=read('e27-gap-cap-2/66274.json')
    doc=read('scenes/66274.json')
    sheet=read('../../story/msq/quests/66274.json')
    script=read('../../story/scenes/66274.json')
    require(q['questId']==doc['questId']==sheet['id']==script['questId']==66274 and
            q['requirements']['previous']==[66273] and q['level']==23,'next objective')
    rewards(q,sheet,[],[(3347,1),(3345,1),(3343,1),(5825,1)])
    require([(s['seq'],s['type']) for s in q['steps']]==[(0,'accept'),(1,'kill'),(255,'report')],'survey source')
    require([(r['sequence'],r['actor']['id'],[s['scene'] for s in r['scenes']]) for r in doc['interactions']]==
            [(0,1000590,[0,1]),(1,2001949,[3]),(1,2001950,[5]),(1,2001951,[6]),(1,2001952,[10]),(1,2001953,[11]),
             (255,1000590,[12])],'survey scenes')
    for npc in (q['issuer'],q['receiver']):
        require((npc['enpcBaseId'],npc['levelRow'],npc['territoryId'])==(1000590,1146551,153),'tavern handoff')
    scenes={s['scene']:s['steps'] for s in script['scenes']}
    require(all(any(s.get('speakerKey')=='POP_MESSAGE_000' for s in scenes[n]) for n in (3,5)) and
            all([s['method'] for s in scenes[n]]==['return'] for n in (2,4,6,7,8,9,10,11)),'warning and empty scenes')
    stage=q['steps'][1]
    todo=script['hooks']['GetTodoArgs']['steps'][1]['args']
    require(todo[1]==5 and 'GetQuestUI8AH' in todo[0]['expr'] and stage['todos'][0]['counterMax']==5,'five sites')
    levels=sheet['objectives']['todos'][0]['levelDetails']
    additions=read('../npcs-additions/153.json')['levelOnlyEobjs']
    require(len(levels)==len(stage['targetEobj'])==5,'five Level-only objects')
    for i,(level,obj) in enumerate(zip(levels,stage['targetEobj'])):
        site=4268899+i
        base=2001949+i
        row,=[r for r in additions if (r['levelRow'],r['eobjBaseId'])==(site,base)]
        require((level['levelId'],level['levelType'],level['object'])==(site,45,base) and
                (obj['territoryId'],obj['levelRow'],obj['eobjId'])==(153,site,base) and
                script['defines'][f'EOBJECT{i}']['value']==base and dist(row['position'],obj['position'])<.01 and
                dist(row['position'],level['position'])<.01,'survey placement')
    ordered=sheet['objectives']['sequences'][0]['listeners']
    require([r['id'] for r in ordered]==[2001949,55,2001950,61,64,2001951,2001952,2001953],'listener order')
    require([(k['eventEnemy']['levelRow'],k['bnpcBaseId'],k['bnpcNameId']) for k in stage['kills']]==
            [(4278548,55,57),(4278551,61,58),(4278555,64,61)],'three placements')
    for i,k in enumerate(stage['kills']):
        pos=k['eventEnemy']['placement']['position']
        nearest=min(range(5),key=lambda n:dist(pos,levels[n]['position']))
        require(nearest==(0 if i==0 else 1),'review inferred ambush grouping')


    layout=read('../npcs/153.json')
    npc,=[r for r in layout['npcs'] if (r['instanceId'],r['enpcBaseId'])==(1146551,1000590)]
    require(not any(2001949<=r['eobjBaseId']<=2001953 for r in layout['eobjs']),'recheck Level fallback')
    require(stage['todos'][0]['counter']=='UI8AH' and len(stage['todos'])==1,'search counter')
    for i,k in enumerate(stage['kills']):
        enemy=k['eventEnemy']
        p=enemy['placement']
        require(p['levelId']==enemy['levelRow']==script['defines'][f'ENEMY{i}']['value'] and
                (p['levelType'],p['territoryId'],p['object'])==(9,153,k['bnpcBaseId']),'ambush evidence')
    for obj in stage['targetEobj']:
        obj.update(layoutInstanceId=obj['levelRow'],yaw=0.0,layer=None,evidence='Level Type 45, synthetic layout ID and yaw')
    q.pop('e27')
    q.update(sceneMapFile='trial/scenes/66274.json',sceneDispatch='inferred',gates=[],capabilities=[],
             trial=dict(switch='OF_SURVEY',source='TC Level, listeners, search counter, static scene roles',
                        eventEnemies=stage['kills'],status='OPEN',
                        openQuestions=['Search object orientation and Level fallback visibility',
                                       'Scene dispatch for five sites and timing of ambushes',
                                       'One enemy at site one and two at site two inferred from listener order and proximity']))
    stage.update(type='station-proof',kills=[])
    stage['todos'][0]['qty']=5
    require(len(stage['interactions'])==5,'search count')
    mapped=iter(doc['interactions'])
    for step in q['steps']:
        if step['seq']!=1:
            target,=step['targetEnpc']
            require((target['enpcBaseId'],target['levelRow'],target['territoryId'])==(1000590,1146551,153) and
                    dist(npc['position'],target['position'])<.01 and len(step['interactions'])==1,'counter NPC')
        for i,rule in enumerate(step['interactions']):
            row=next(mapped)
            actor=row['actor']['id']
            site=4268899+i if step['seq']==1 else 1146551
            require(rule['actorId']==actor and row['sequence']==step['seq'] and row['playPlan']==rule['playPlan'] and
                    row['headScene']==rule['headScene']==row['scenes'][0]['scene'] and
                    [v['scene'] for v in row['playPlan']]==[v['scene'] for v in row['scenes']],'scene plan')
            row.update(stepType=step['type'])
            for interaction in (rule,row):
                interaction.update(placement=dict(territoryId=153,levelRow=site))
    for entry in doc['noScene']:
        if entry['sequence']==1:
            entry['stepType']='station-proof'
    doc.update(override='OPEN. Order-based scene candidates. Only host receipts prove searches and defeats.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True)
    return {'trial/66274.json':q,'trial/scenes/66274.json':doc}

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
    print('PASS 66274: 5 Level searches, 3 enemy rows, UI8AH, report. Scene matching and ambush groups OPEN.')
