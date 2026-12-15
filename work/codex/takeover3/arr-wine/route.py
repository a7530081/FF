"""Offline comparison of wine/return reports and the next forest survey."""
import argparse
import json
from math import dist
from pathlib import Path

QUESTS=Path(__file__).resolve().parents[4]/'data/original-client/quests'


def read(rel):
    return json.loads((QUESTS/rel).read_bytes())


def require(ok,label):
    if not ok:
        raise ValueError('wine: '+label)


def rewards(q,sheet,items,choices):
    for row in (q['rewards'],sheet['rewards']):
        require(row['gil']==0 and [(r['itemId'],r['count']) for r in row['items']]==items and
                [(r['itemId'],r['count']) for r in row['optionalItems']]==choices,'reward '+str(q['questId']))


def report(q,prior,receiver,zone,place,item,qty,vars_row):
    qid=q['questId']
    sheet=read(f'../../story/msq/quests/{qid}.json')
    script=read(f'../../story/scenes/{qid}.json')
    doc=read(f'scenes/{qid}.json')
    require(qid==sheet['id']==script['questId']==doc['questId'] and q['level']==23 and
            q['requirements']['previous']==[prior],'quest '+str(qid))
    for seq,actor,territory,site,chain in [(0,1006193,139,4250526,[0,1]),(255,receiver,zone,place,[2,3])]:
        step,=[s for s in q['steps'] if s['seq']==seq]
        npc,=step['targetEnpc']
        require((npc['enpcBaseId'],npc['territoryId'],npc['levelRow'])==(actor,territory,site),'NPC')
        point,=[n for n in read(f'../npcs/{territory}.json')['npcs'] if n['instanceId']==site and n['enpcBaseId']==actor]
        require(dist(point['position'],npc['position'])<.01,'NPC coordinates')
        binding,=step['interactions']
        mapped,=[r for r in doc['interactions'] if r['sequence']==seq and r['actor']['id']==actor]
        require(binding['playPlan']==mapped['playPlan'] and [s['scene'] for s in mapped['scenes']]==chain==
                [s['scene'] for s in binding['playPlan']],'scene chain')
        if seq==255:
            condition=binding['playPlan'][1]['when']
            require(binding['handsOverItems'] and binding['playPlan'][1]['playAfter']==2 and
                    (condition['returnIndex'],condition['op'],condition['value'])==(0,'==',1),'trade confirmation')
            # 66273 repeats a definition in its generated trade list. Do not sum duplicates.
            require({r['eventItemId'] for r in binding['tradeItems']}=={item},'trade identity')
    scenes={s['scene']:s['steps'] for s in script['scenes']}
    require(any(s['method']=='NpcTrade' for s in scenes[2]) and
            {'QuestReward','QuestCompleted','CancelNpcTrade'}.issubset({s['method'] for s in scenes[3]}),'reward flow')
    row,=[r for r in vars_row['seqs'] if r['seq']==255]
    slot,=row['items']
    require((slot['eventItemId'],slot['var'],slot['seed'])==(item,'UI8BH',qty),'report seed')
    if qid==69397:
        rewards(q,sheet,[(31330,1)],[])
    else:
        rewards(q,sheet,[],[(3574,1),(3570,1),(3572,1),(5824,2)])
        require(script['defines']['ITEM0']['value']==2000594 and sheet['itemsUsed'][0]['eventItemId']==2000594,
                'wine item')
        trade,=[s for s in script['hooks']['GetNpcTradeItemInfo']['steps'] if s['args']]
        require(trade['condition'].endswith('p2 == SEQ_FINISH and p3 == ACTOR1') and
                trade['args']==[dict(expr='{1={1=ITEM0, 2=1, 3=false, 4=0, 5=0, 6=0, 7=0, 8=0}}[p1]')],
                'one bottle only')


def survey():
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


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true',help='read only (default)')
    parser.parse_args()
    quests={q['questId']:q for q in read('playable.json')['quests']}
    variables={v['questId']:v for v in read('quest-vars.json')['quests']}
    report(quests[69397],69396,1006193,139,4250526,2003009,3,variables[69397])
    report(quests[66273],69397,1000590,153,1146551,2000594,1,variables[66273])
    survey()
    print('PASS 69397 and 66273 report chains, rewards and 66274 handoff')
    print('PASS 66274 five Level placements, ambush groups inferred by order and proximity. Live OPEN.')
