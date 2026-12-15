"""Build the optional 69394 trial using zone 152 layouts and existing ambient spawns."""
import argparse
import json
from pathlib import Path

QUESTS=Path(__file__).resolve().parents[4]/'data/original-client/quests'


def read(path):
    return json.loads((QUESTS/path).read_bytes())


def require(ok,label):
    if not ok:
        raise ValueError('mushrooms: '+label)


def ambient(kills,rows):
    require([(k['bnpcBaseId'],k['bnpcNameId'],k['qty'],k['counter'],k['spawnTerritories']) for k in kills]==
            [(179,223,1,'UI8BL',[152]),(7,2157,1,'UI8BH',[152])],'species')
    seen=set()
    for base,name,level in [(179,223,20),(7,2157,21),(7,7,16)]:
        group,=[g for g in rows if (g['bnpcBase']['value'],g['bnpcName']['id']['value'])==(base,name)]
        ids={p['instanceId'] for p in group['points']}
        require(len(ids)==len(group['points'])==8 and not ids.intersection(seen) and
                all(p['level']==level and p['nonpopRaw']==0 and p['layer']=='LVD_BNPC_PUB_02'
                    for p in group['points']),'spawn '+str(name))
        seen.update(ids)
        if name!=7:
            require(group['bnpcName']['tcName']['value']==next(k['name'] for k in kills if k['bnpcNameId']==name),
                    'species name')
    # The level 16 flies share base 7. Never place them in the objective.


def build():
    q,=[r for r in read('definitions-e25d.json')['quests'] if r['questId']==69394]
    doc=read('scenes/69394.json')
    sheet=read('../../story/msq/quests/69394.json')
    script=read('../../story/scenes/69394.json')
    layout=read('../npcs/152.json')
    require(q['questId']==doc['questId']==script['questId']==sheet['id']==69394 and
            q['nativeId']==doc['nativeId']==script['nativeId']==sheet['nativeId'] and q['requirements']['previous']==[69393]
            and q['level']==21 and not q['capabilities'],'identity')
    require([(s['seq'],s['type']) for s in q['steps']]==[(0,'accept'),(1,'talk'),(2,'kill'),(255,'report')],'steps')
    require(q['rewards']['gil']==1285 and not q['rewards']['optionalItems'],'reward')
    require([script['defines'][k]['value'] for k in ('ACTOR0','ACTOR1','ACTOR2','EOBJECT0','EOBJECT1','EOBJECT2',
            'ENEMY0','ENEMY1','ITEM0','QST_ACCEPT_CHECK')]==[1006675,1000584,1000580,2001913,2001914,2001915,
            179,7,2003005,66254],'roles')
    scenes={s['scene']:s['steps'] for s in script['scenes']}
    require(all([x['method'] for x in scenes[n]]==['return'] for n in range(3,9)),'empty handlers')
    require(any(x['method']=='CancelEventScene' and 'QST_ACCEPT_CHECK' in x['condition'] for x in scenes[0]) and
            any(x.get('speakerKey')=='IMEDIA' for x in scenes[2]) and
            any(x['method']=='NpcTrade' for x in scenes[9]) and
            any(x['method']=='QuestReward' for x in scenes[10]),'scene roles')
    stage=q['steps'][2]
    ambient(stage['kills'],read('../spawns/152.json')['ambient'])
    require([(t['qty'],t['counter']) for t in stage['todos']]==[(1,'UI8BL'),(1,'UI8BH'),(3,'UI8AL')],'counters')
    require([(v['sequence'],i['eventItemId'],i['var']) for v in doc['eventItemVars'] for i in v['items']]==
            [(2,2003005,'UI8CH'),(255,2003005,'UI8BH')],'inventory')
    require([(t['qty'],t['levels']) for t in sheet['objectives']['todos']]==
            [(1,[1146520]),(1,[4288610]),(1,[4288611]),(3,[4309033,4309035,4309036]),(1,[1146516])] and
            all(d['levelType']==51 for t in sheet['objectives']['todos'][1:4] for d in t['levelDetails']),'search areas')
    require([o['eobjId'] for o in stage['targetEobj']]==[2001913,2001914,2001915],'three mushrooms')
    for i,obj in enumerate(stage['targetEobj']):
        placed,=[p for p in layout['eobjs'] if p['eobjBaseId']==obj['eobjId']]
        require((placed['instanceId'],placed['layer'])==(4268626+i,'QST_GaiUsa104'),'quest layer')
        # The trial's levelRow slot holds the layout instance, not a type 51 search circle.
        obj.update(territoryId=152,levelRow=placed['instanceId'],layoutInstanceId=placed['instanceId'],
                   position=placed['position'],yaw=placed['yaw'],layer=placed['layer'],evidence='client-layout')
    for seq,actor,site,chain in [(0,1006675,4250368,[0,1]),(1,1000584,1146520,[2]),
                                 (2,2001913,4268626,[3]),(2,2001914,4268627,[4]),(2,2001915,4268628,[8]),
                                 (255,1000580,1146516,[9,10])]:
        step,=[s for s in q['steps'] if s['seq']==seq]
        if seq!=2:
            npc,=step['targetEnpc']
            placed,=[p for p in layout['npcs'] if p['instanceId']==site and p['enpcBaseId']==actor]
            require((npc['territoryId'],npc['enpcBaseId'],npc['levelRow'])==(152,actor,site) and
                    max(abs(a-b) for a,b in zip(placed['position'],npc['position']))<.01,'NPC')
        it,=[d for d in doc['interactions'] if d['sequence']==seq and d['actor']['id']==actor]
        rule,=[r for r in step['interactions'] if r['actorId']==actor]
        require(it['playPlan']==rule['playPlan'] and [x['scene'] for x in it['playPlan']]==chain==
                [x['scene'] for x in it['scenes']] and it['completesStep']==rule['completesStep']==(seq!=2),'dispatch')
        for row in (it,rule):
            row['placement']=dict(territoryId=152,levelRow=site)
            if seq==1:
                row['confidence']='inferred-speaker'
            if seq==255:
                trade,=row['tradeItems']
                require(row['handsOverItems'] and trade['eventItemId']==2003005 and
                        row['playPlan'][1]['when']['value']==1,'report')
                trade['count']=3
        if seq==1:
            it['basis']=['Only IMEDIA dialogue in the local script and only NPC objective of sequence 1']
    q.update(sceneMapFile='trial/scenes/69394.json',sceneDispatch='inferred',gates=[],
             trial=dict(switch='OF_QUEST_TRIAL',source='TC objectives, zone 152 layouts, ambient roster and static script',
                        unverified=['Ambient names from reference mapping','Empty handlers 3 through 8 and gathering timing',
                                    'Three-item report and scene 0 cancellation']))
    doc.update(override='Trial only. Layout IDs replace absent object rows. Empty handler order remains inferred.')
    doc['readiness'].update(stepsWithOrderDpOnly=[],mappedForPlay=False,mappedButUnconfirmed=True)
    return {'trial/69394.json':q,'trial/scenes/69394.json':doc}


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
    print('PASS 69394: 2 x 8 ambient candidates, 8 excluded flies, 3 layout objects, report 2003005 x3')
