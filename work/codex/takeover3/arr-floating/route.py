"""Offline check and explicit export for the two parallel Floating Village trials."""
import argparse
import json
from math import dist
from pathlib import Path

QUESTS=Path(__file__).resolve().parents[4]/'data/original-client/quests'


def read(path):
    return json.loads((QUESTS/path).read_bytes())


def require(ok,label):
    if not ok:
        raise ValueError('floating: '+label)


def search(stage,lua,sheet,scenes):
    require(stage['type']=='kill' and lua['defines']['ENEMY0']['value']==4285321 and
            lua['defines']['EOBJECT0']['value']==2001982 and scenes[3][0]['method']=='ScenarioMessage',
            'search cue')
    require([(v['id'],v.get('layoutInstanceId')) for v in sheet['objectives']['sequences'][0]['listeners']]
            ==[(2001982,None),(1899,4285321)],'search and enemy')
    enemy,=stage['kills']
    placement=enemy['eventEnemy']['placement']
    require((enemy['eventEnemy']['levelRow'],enemy['bnpcBaseId'],enemy['bnpcNameId'])==(4285321,1899,1985)
            and (placement['levelId'],placement['object'],placement['territoryId'],placement['levelType'])==
            (4285321,1899,154,9),'enemy Level')
    group,=[g for g in read('../spawns/154.json')['separate']['legacyQuest']
            if any(p['instanceId']==4285321 for p in g['points'])]
    point,=[p for p in group['points'] if p['instanceId']==4285321]
    name=group['bnpcName']
    require(group['layer']=='QST_GaiUsa802' and group['bnpcBase']['value']==1899 and
            name['id']['value']==1985 and name['id']['tier']=='legacy_layout_candidate' and
            name['tcName']['tier']=='client_sheet' and name['tcName']['value']==enemy['name'] and
            point['level']==29 and dist(point['position'],placement['position'])<.01,'legacy candidate')
    enemy.update(nameEvidence='legacy_layout_candidate',nameLabel='TC Level and text. NameId and level from '
                 'legacyQuest matching placement and base. Nameplate OPEN.')
    return dict(eventEnemies=[enemy],contract=['Require confirmed search at 4273283 and live defeat at 4285321.'],
                unverified=['Search confirmation and timing of warning 3','Enemy nameplate and level'])


def crystals(q,lua,sheet,scenes):
    _,rock,fragments,report=q['steps']
    require(rock['type']==fragments['type']=='interact-eobj' and
            [lua['defines'][f'EOBJECT{i}']['value'] for i in range(6)]==list(range(2001983,2001989)) and
            [lua['defines'][k]['value'] for k in ('ITEM0','ITEM1')]==[2000616,2000617],'rock and crystals')
    require([(x['id'],x['role']) for x in sheet['objectives']['sequences'][0]['listeners']]==
            [(2001983,'present'),(2001983,'target')] and len(rock['targetEobj'])==2 and
            rock['targetEobj'][0]==rock['targetEobj'][1],'one rock with two listeners')
    rock['targetEobj']=rock['targetEobj'][:1]
    require([(r['method'],r['args']) for r in scenes[2]]==[('Inventory',[True]),('return',[])] and
            scenes[3][0]['method']=='PlayQuestGimmickReaction' and
            all([p['method'] for p in scenes[i]]==['return'] for i in range(4,14)),'use and empty handlers')
    counter,=fragments['todos']
    require((counter['counter'],counter['counterMax'])==('UI8AH',5),'total')
    counter['qty']=5
    variables,=[v for v in read('quest-vars.json')['quests'] if v['questId']==66323]
    slots={s['seq']:s for s in variables['seqs']}
    require(slots[2]['kind']=='per-target' and [(v['id'],v['var']) for v in slots[2]['targets']]==
            list(zip(range(2001984,2001989),['UI8AL','UI8BH','UI8BL','UI8CH','UI8CL'])),'distinct sites')
    for seq,expected in [(1,[(2000616,'UI8BH',1)]),(2,[(2000616,'UI8DH',0),(2000617,'UI8DL',0)]),
                         (255,[(2000616,'UI8BH',0),(2000617,'UI8BL',5)])]:
        require([(x['eventItemId'],x['var'],x['seed']) for x in slots[seq]['items']]==expected,'slot '+str(seq))
        args=lua['hooks']['GetEventItems']['steps'][3 if seq==255 else seq]['args']
        require([(a['define'],b['expr']) for a,b in zip(args[::3],args[1::3])]==
                [('ITEM'+str(item-2000616),f'p1:GetQuest{var}(p0:GetQuestId())') for item,var,_ in expected],
                'item script')
    trade,=[v for v in lua['hooks']['GetNpcTradeItemInfo']['steps'] if v['args']]
    require(trade['condition'].endswith('p2 == SEQ_FINISH and p3 == ACTOR0') and trade['args']==[
            dict(expr='{1={1=ITEM1, 2=5, 3=false, 4=0, 5=0, 6=0, 7=0, 8=0}}[p1]')] and
            any(v['method']=='NpcTrade' for v in scenes[14]),'only five charged crystals')
    rule,=report['interactions']
    gate=rule['playPlan'][1]
    require(rule['handsOverItems'] and rule['confidence']=='structure' and gate['playAfter']==14 and
            (gate['when']['returnIndex'],gate['when']['op'],gate['when']['value'])==(0,'==',1) and
            [v['eventItemId'] for v in rule['tradeItems']]==[2000616,2000617],'trade condition')
    rule['tradeItems']=[dict(rule['tradeItems'][1],count=5)]
    return dict(contract=['Require confirmed item 2000616 on 4273290. Empty inventory return is not confirmation.',
                          'Count five distinct placements, then trade 2000617 x5 at scene 14 before reward 15.'],
                unverified=['Item use reply and timing of reaction 3','Alignment of empty crystal handlers'])


def build():
    defs={q['questId']:q for q in read('definitions-e25d.json')['quests'] if q['questId'] in (66322,66323,66335)}
    join=defs[66335]['requirements']
    require(join['previousJoin']=='all' and sorted(join['previous'])==[66322,66323] and
            any(q['questId']==69400 for q in read('playable.json')['quests']),'fork and join')
    layout=read('../npcs/154.json')
    additions=read('../npcs-additions/154.json')['levelOnlyEobjs']
    sites=dict(zip(range(2001982,2001989),[4273283,4273290,4273291,4273292,4273293,4273294,4273296]))
    require(not any(p['eobjBaseId'] in sites for p in layout['eobjs']),'review Level fallback')
    result={}
    for qid,npc,site,seqs,chains in [
        (66322,1006242,4256814,[0,1,255],[[0,1],[3],[4]]),
        (66323,1006241,4256813,[0,1,2,255],[[0,1],[2],[3],[4],[5],[6],[12],[13],[14,15]])]:
        q=defs[qid]
        lua=read(f'../../story/scenes/{qid}.json')
        sheet=read(f'../../story/msq/quests/{qid}.json')
        doc=read(f'scenes/{qid}.json')
        require(qid==lua['questId']==sheet['id']==doc['questId'] and q['requirements']['previous']==[69400] and
                q['level']==28 and [s['seq'] for s in q['steps']]==seqs and lua['defines']['ACTOR0']['value']==npc,'identity')
        for r in (q['rewards'],sheet['rewards']):
            require(r['gil']==1320 and not r['items'] and not r['optionalItems'],'reward')
        scenes={v['scene']:v['steps'] for v in lua['scenes']}
        require(any(v['method']=='QuestAccepted' for v in scenes[1]) and
                {'QuestReward','QuestCompleted'}.issubset({v['method'] for v in scenes[chains[-1][-1]]}),'accept/report')
        person,=[p for p in layout['npcs'] if p['instanceId']==site and p['enpcBaseId']==npc]
        for target in (q['issuer'],q['receiver'],q['steps'][0]['targetEnpc'][0],q['steps'][-1]['targetEnpc'][0]):
            require((target['territoryId'],target['enpcBaseId'],target['levelRow'])==(154,npc,site) and
                    dist(person['position'],target['position'])<.01,'issuer/receiver')
        stage=q['steps'][1]
        trial=search(stage,lua,sheet,scenes) if qid==66322 else crystals(q,lua,sheet,scenes)
        stage.update(type='station-proof',kills=[])
        for st in q['steps'][1:-1]:
            todo=sheet['objectives']['todos'][st['seq']-1]
            require([p['levelRow'] for p in st['targetEobj']]==todo['levels'],'target order')
            for obj in st['targetEobj']:
                actor=obj['eobjId']
                row,=[v for v in additions if v['eobjBaseId']==actor and v['levelRow']==sites[actor]]
                require(obj['territoryId']==154 and obj['levelRow']==sites[actor] and
                        dist(obj['position'],row['position'])<.01 and abs(obj['radius']-row['radius'])<.01,'Level point')
                obj.update(layoutInstanceId=sites[actor],yaw=0.0,layer=None,
                           evidence='Level Type 45. Layout ID and orientation are fallback values.')
        require([[s['scene'] for s in i['scenes']] for i in doc['interactions']]==chains and
                sum(len(st['interactions']) for st in q['steps'])==len(chains),'scenes')
        for st in q['steps']:
            for rule in st['interactions']:
                actor=rule['actorId']
                it,=[r for r in doc['interactions'] if r['headScene']==rule['headScene']]
                require((it['sequence'],it['actor']['id'])==(st['seq'],actor) and rule['playPlan']==it['playPlan'] and
                        [s['scene'] for s in rule['playPlan']]==[s['scene'] for s in it['scenes']],'scene plan')
                if st is stage:
                    rule['completesStep']=it['completesStep']=False
                    it['nextSequenceOnComplete']=None
                it.update(stepType=st['type'],tradeItems=rule['tradeItems'])
                rule['placement']=it['placement']=dict(territoryId=154,levelRow=site if actor==npc else sites[actor])
        for row in doc['noScene']:
            if row['sequence']==1:
                row['stepType']='station-proof'
        trial['unverified'].append('Visibility and orientation of Level-only objects')
        trial.update(switch='OF_FLOATING',requires='OF_QUEST_TRIAL=66322,66323',
                     source='definitions-e25d, TC listeners, zone 154 Level additions and static scene roles')
        q.update(sceneMapFile=f'trial/scenes/{qid}.json',gates=[],capabilities=[],sceneDispatch='inferred',trial=trial)
        doc.update(override='Trial. Require independent host evidence for sequence 1. Level fallback unconfirmed.')
        doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True)
        result[f'trial/{qid}.json']=q
        result[f'trial/scenes/{qid}.json']=doc
    return result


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
    print('PASS 66322 and 66323: search, use, five crystals, report, 66335 join. Live OPEN.')
