"""Rebuild opt-in 66292 from the local beacon and event enemy evidence."""
import argparse
from math import dist
import json
from pathlib import Path

QUESTS=Path(__file__).resolve().parents[4]/'data/original-client/quests'


def read(path):
    return json.loads((QUESTS/path).read_bytes())


def require(ok,label):
    if not ok:
        raise ValueError('beacon: '+label)


def build():
    q=read('e27-gap-cap-3/66292.json')['definition']
    doc=read('scenes/66292.json')
    lua=read('../../story/scenes/66292.json')
    sheet=read('../../story/msq/quests/66292.json')
    layout=read('../npcs/145.json')
    require(q['questId']==doc['questId']==lua['questId']==sheet['id']==66292 and q['level']==25 and
            q['requirements']['previous']==[66284] and q['rewards']['gil']==sheet['rewards']['gil']==1516 and
            not q['rewards']['items'] and not q['rewards']['optionalItems'],'identity and reward')
    require([(x['seq'],x['type']) for x in q['steps']]==[(0,'accept'),(1,'kill'),(255,'report')],'route')
    accept,step,report=q['steps']
    require([lua['defines'][k]['value'] for k in ('ACTOR0','EOBJECT0','ENEMY0','ITEM0','ITEM1')]==
            [1006196,2001965,4279981,2000604,2000935],'script constants')
    merchant,=[p for p in layout['npcs'] if p['instanceId']==4250571 and p['enpcBaseId']==1006196]
    for st in (accept,report):
        target,=st['targetEnpc']
        require((target['territoryId'],target['enpcBaseId'],target['levelRow'])==(145,1006196,4250571) and
                dist(target['position'],merchant['position'])<.01,'merchant')
    obj,=[p for p in layout['eobjs'] if p['instanceId']==4269998 and p['eobjBaseId']==2001965]
    require(obj['layer']=='QST_GaiUsa504' and len(step['targetEobj'])==2 and
            all((p['territoryId'],p['levelRow'],p['eobjId'])==(145,4269998,2001965) and
                dist(p['position'],obj['position'])<.01 for p in step['targetEobj']),'duplicate beacon')
    marker=step['targetEobj'][0]
    marker.update(position=obj['position'],yaw=obj['yaw'],layer=obj['layer'],layoutInstanceId=4269998,
                  evidence='client-layout')
    enemy,=step['kills']
    level=enemy['eventEnemy']['placement']
    require((enemy['eventEnemy']['levelRow'],enemy['bnpcBaseId'],enemy['bnpcNameId'])==(4279981,363,1997) and
            (level['levelId'],level['levelType'],level['territoryId'],level['object'])==(4279981,9,145,363) and
            sheet['enemies'][0]['layoutInstanceId']==4279981,'enemy placement')
    group,=[g for g in read('../spawns/145.json')['separate']['legacyQuest']
            if any(p['instanceId']==4279981 for p in g['points'])]
    point,=[p for p in group['points'] if p['instanceId']==4279981]
    name=group['bnpcName']
    require(group['layer']==obj['layer'] and group['bnpcBase']['value']==363 and
            name['id']['value']==1997 and name['id']['tier']=='legacy_layout_candidate' and
            name['tcName']['tier']=='client_sheet' and name['tcName']['value']==enemy['name'] and
            dist(point['position'],level['position'])<.01 and point['level']==25,'legacy layout candidate')
    enemy.update(nameEvidence='legacy_layout_candidate',nameLabel='TC Level placement and TC name text. '
                 'Base to NameId and level from spawns/145.json legacyQuest. Live nameplate OPEN.')
    scenes={s['scene']:s['steps'] for s in lua['scenes']}
    require([(p['method'],p['args']) for p in scenes[2]]==[('Inventory',[True]),('return',[])] and
            scenes[3][0]['method']=='ScenarioMessage' and all(s['method']=='return' for s in scenes[7]) and
            any(s['method']=='NpcTrade' for s in scenes[4]) and
            {'QuestReward','QuestCompleted'}.issubset({s['method'] for s in scenes[5]}),'inventory and report')
    trade,=[s for s in lua['hooks']['GetNpcTradeItemInfo']['steps'] if s['args']]
    require(trade['condition'].endswith('p2 == SEQ_FINISH and p3 == ACTOR0') and trade['args']==[
            dict(expr='{1={1=ITEM1, 2=1, 3=false, 4=0, 5=0, 6=0, 7=0, 8=0}}[p1]')],'one amulet')
    vars_row,=[r for r in read('quest-vars.json')['quests'] if r['questId']==66292]
    require([(s['seq'],i['eventItemId'],i['var'],i['seed']) for s in vars_row['seqs'] if s['seq'] in (1,255)
             for i in s['items']]==[(1,2000604,'UI8BH',None),(1,2000935,'UI8BL',None),(255,2000935,'UI8BH',1)],
            'unseeded inventory and report seed')
    stage=lua['hooks']['GetEventItems']['steps']
    require([(i['define'],v['expr']) for args in [stage[1]['args'],stage[2]['args']]
             for i,v in zip(args[::3],args[1::3])]==[
                 ('ITEM0','p1:GetQuestUI8BH(p0:GetQuestId())'),('ITEM1','p1:GetQuestUI8BL(p0:GetQuestId())'),
                 ('ITEM1','p1:GetQuestUI8BH(p0:GetQuestId())')],'script item slots')
    step.update(type='station-proof',targetEobj=[marker],kills=[])
    report.update(targetEobj=[],interactions=[x for x in report['interactions'] if x['actorId']==1006196])
    doc['interactions']=[r for r in doc['interactions'] if r['headScene']!=7]
    doc['unusedScenes'].append(dict(scene=7,role='empty-handler'))
    require([(r['sequence'],r['actor']['id'],[v['scene'] for v in r['scenes']]) for r in doc['interactions']]==
            [(0,1006196,[0,1]),(1,2001965,[2]),(1,2001965,[3]),(255,1006196,[4,5])],'interactive scenes')
    for st in q['steps']:
        for rule in st['interactions']:
            it,=[r for r in doc['interactions'] if r['headScene']==rule['headScene']]
            require(it['sequence']==st['seq'] and it['actor']['id']==rule['actorId'] and
                    rule['playPlan']==it['playPlan'] and
                    [p['scene'] for p in rule['playPlan']]==[p['scene'] for p in it['scenes']],'chain')
            it['stepType']=st['type']
            rule['placement']=it['placement']=dict(territoryId=145,levelRow=4269998 if st is step else 4250571)
            if st is step:
                require(not rule['completesStep'],'scene alone cannot ignite or recover')
            if st is report:
                gate=rule['playPlan'][1]
                require(rule['confidence']=='structure' and rule['handsOverItems'] and gate['playAfter']==4 and
                        (gate['when']['returnIndex'],gate['when']['op'],gate['when']['value'])==(0,'==',1),'trade return')
                for row in (rule,it):
                    item,=row['tradeItems']
                    require(item['eventItemId']==2000935,'trade item')
                    item['count']=1
    q.update(sceneMapFile='trial/scenes/66292.json',sceneDispatch='inferred',gates=[],capabilities=[],
             trial=dict(switch='OF_BEACON',requires='OF_QUEST_TRIAL=66292',eventEnemies=[enemy],
                        source='e27-gap-cap-3, TC Level, zone 145 layout and legacyQuest',
                        contract=['Host grants one 2000604 in UI8BH. Inventory return [] is not ignition.',
                                  'Confirm use at 4269998 before warning 3. Consume fuel once.',
                                  'Defeat 4279981 then recover 2000935 from the same positive life in the same attempt.',
                                  'Item1 moves from UI8BL to UI8BH for report. Trade 4 before reward 5.'],
                        unverified=['Inventory use and cancel responses','Enemy nameplate and level','Warning timing']))
    doc.update(override='Trial. Separate inventory and warning. Only host-confirmed ignition starts combat.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True)
    return {'trial/66292.json':q,'trial/scenes/66292.json':doc}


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
    print('PASS 66292: beacon, legacy candidate 1997, slots and report. Use reply and nameplate OPEN.')
