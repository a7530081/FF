"""Read-only cross-check for 69396 and 69397 using the existing project data."""
import argparse
import json
from pathlib import Path

QUESTS=Path(__file__).resolve().parents[4]/'data/original-client/quests'


def read(path):
    return json.loads((QUESTS/path).read_bytes())


def require(ok,label):
    if not ok:
        raise ValueError('keepsake: '+label)


def event_item(record,iid):
    # These particular dialogue rows reference a three-byte EventItem sheet id.
    return b'EventItem\xf6'+iid.to_bytes(3,'big') in bytes.fromhex(record['rawHex'])


def check_keepsake(q,variables):
    script=read('../../story/scenes/69396.json')
    sheet=read('../../story/msq/quests/69396.json')
    doc=read('scenes/69396.json')
    require(q['questId']==script['questId']==sheet['id']==doc['questId']==69396 and
            q['nativeId']==script['nativeId']==sheet['nativeId']==doc['nativeId'] and
            q['requirements']['previous']==[69395] and q['level']==23,'identity')
    require([i['itemId'] for i in q['rewards']['optionalItems']]==[27653,2725,2719,5825] and
            q['rewards']['gil']==0,'reward choices')
    defs=script['defines']
    require([defs[k]['value'] for k in ('QST_ACCEPT_CHECK','ITEM0','ITEM1')]==[66269,2003008,2003007],'items and lock')
    scenes={s['scene']:s['steps'] for s in script['scenes']}
    require(any(s['method']=='CancelEventScene' and 'QST_ACCEPT_CHECK' in s['condition'] for s in scenes[0]),
            'legacy exclusion')
    route=[(0,153,1000590,1146551,[0,1]),(1,129,1003272,4069594,[2]),(2,129,1001208,2073887,[3,4]),
           (3,129,1007721,4489524,[5]),(4,138,1003393,4147201,[6]),(255,139,1006193,4250526,[8,9])]
    require([step['seq'] for step in q['steps']]==[s[0] for s in route],'sequences')
    for i,(seq,zone,actor,site,chain) in enumerate(route):
        step=q['steps'][i]
        target,=step['targetEnpc']
        require((target['territoryId'],target['enpcBaseId'],target['levelRow'])==(zone,actor,site)
                and defs['ACTOR'+str(i)]['value']==actor,'target')
        pos,=[n for n in read(f'../npcs/{zone}.json')['npcs'] if n['enpcBaseId']==actor and n['instanceId']==site]
        require(max(abs(x-y) for x,y in zip(pos['position'],target['position']))<.01,'placement '+str(site))
        if seq:
            todo,=[t for t in sheet['objectives']['todos'] if t['completesSeq']==seq]
            require(todo['levels']==[site],'objective')
        rule,=[r for r in step['interactions'] if r['completesStep']]
        it,=[r for r in doc['interactions'] if r['sequence']==seq and r['completesStep']]
        require(rule['actorId']==it['actor']['id']==actor and [p['scene'] for p in rule['playPlan']]==chain==
                [p['scene'] for p in it['scenes']],'scene order')
    require(any(it['sequence']==4 and it['actor']['id']==1007721 and it['headScene']==7 and
                not it['completesStep'] for it in doc['interactions']),'optional dock line')
    # The timelines and object references support acquisition timing by inference.
    for scene in (1,2):
        require(any(s['method']=='PlayActionTimeline' and s['args'][0].get('define')=='ACTION_TIMELINE_EVENT_ITEM'
                    for s in scenes[scene]),'item timeline')
    journal=sheet['text']['journal']
    require(event_item(journal[2],2003007) and event_item(journal[5],2003008),'journal trade items')
    for key in ('BAENSYNG_000_012','KYOKYOROON_000_021'):
        dialogue,=[d for d in sheet['text']['dialogue'] if d['key']==key]
        require(event_item(dialogue,2003007),'fresh egg dialogue')
    # The two literal one-item rows are more specific than the generic scene-map
    # tradeItems list, which includes both carried items at the first handover.
    trades=[r for r in script['hooks']['getNpcTradeItemInfo']['steps'] if r['args']]
    require(len(trades)==2,'two trades')
    for row,(seq,actor,item,scene) in zip(trades,[('SEQ_2','ACTOR2','ITEM1',3),('SEQ_FINISH','ACTOR5','ITEM0',8)]):
        require(row['condition'].endswith(f'p2 == {seq} and p3 == {actor}') and
                row['args']==[dict(expr='{1={1='+item+', 2=1, 3=false, 4=0, 5=0, 6=0, 7=0, 8=0}}[p1]')] and
                any(s['method']=='NpcTrade' for s in scenes[scene]),'literal trade '+str(scene))
    egg=(2003007,'UI8BH')
    ring=(2003008,'UI8BH')
    both=[egg,(2003008,'UI8BL')]
    require([(s['seq'],[(i['eventItemId'],i['var']) for i in s['items']]) for s in variables['seqs']]==
            [(0,[ring]),(1,both),(2,both),(3,[ring]),(4,[ring]),(255,[ring])],'carried item slots')


def check_wine(q,variables):
    script=read('../../story/scenes/69397.json')
    sheet=read('../../story/msq/quests/69397.json')
    require(q['requirements']['previous']==[69396] and q['level']==23 and
            script['defines']['QST_ACCEPT_CHECK']['value']==66270,'wine quest')
    kill,=q['steps'][1]['kills']
    require((kill['bnpcBaseId'],kill['bnpcNameId'],kill['qty'],kill['counter'])==(28,28,3,'UI8BH'),'three coeurls')
    area,=sheet['objectives']['todos'][0]['levelDetails']
    require((area['levelId'],area['levelType'])==(4309562,51),'search area')
    group,=[g for g in read('../spawns/139.json')['ambient'] if
            (g['bnpcBase']['value'],g['bnpcName']['id']['value'])==(28,28)]
    require(sorted(p['instanceId'] for p in group['points'])==[4125808,4125810,4125812,4125815,4125820,4125822] and
            all(p['level']==23 and p['nonpopRaw']==0 for p in group['points']),'six ambient candidates')
    row,=[r for r in script['hooks']['getNpcTradeItemInfo']['steps'] if r['args']]
    require(row['condition'].endswith('p2 == SEQ_FINISH and p3 == ACTOR0') and
            row['args']==[dict(expr='{1={1=ITEM0, 2=3, 3=false, 4=0, 5=0, 6=0, 7=0, 8=0}}[p1]')] and
            script['defines']['ITEM0']['value']==2003009,'three whiskers')
    require([(v['seq'],item['var'],item['seed']) for v in variables['seqs'] for item in v.get('items',[])
             if item['eventItemId']==2003009]==[(1,'UI8BH',None),(255,'UI8BH',3)],'whisker counters')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true',help='check existing inputs without writing files (default)')
    parser.parse_args()
    quests={q['questId']:q for q in read('playable.json')['quests']}
    variables={v['questId']:v for v in read('quest-vars.json')['quests']}
    check_keepsake(quests[69396],variables[69396])
    check_wine(quests[69397],variables[69397])
    print('PASS 69396: 6 placements. Egg 2003007 x1 then earring 2003008 x1. Acquire timing inferred.')
    print('PASS 69397: 6 ambient candidates, three whiskers. Spawn grounding not checked.')
