"""Read-only check of Buscarron objectives, item hooks and subsequent trades."""
import argparse
import json
from pathlib import Path

QUESTS=Path(__file__).resolve().parents[4]/'data/original-client/quests'


def read(path):
    return json.loads((QUESTS/path).read_bytes())


def require(ok,label):
    if not ok:
        raise ValueError('tavern: '+label)


def check_tavern(q,variables):
    script=read('../../story/scenes/69395.json')
    sheet=read('../../story/msq/quests/69395.json')
    doc=read('scenes/69395.json')
    layout=read('../npcs/153.json')
    require(q['questId']==script['questId']==sheet['id']==doc['questId']==69395 and
            q['nativeId']==script['nativeId']==sheet['nativeId']==doc['nativeId'] and
            q['requirements']['previous']==[66261] and q['level']==22,'identity')
    ids={k:script['defines'][k]['value'] for k in ('ACTOR0','ACTOR1','ACTOR2','ITEM0','QST_ACCEPT_CHECK')}
    require(list(ids.values())==[1000590,1002934,1002935,2003006,66262],'roles and legacy lock')
    require([(i['instruction'],i['eventItemId']) for i in sheet['itemsUsed']]==[('ITEM0',2003006)],'bucket')
    require([t['levels'] for t in sheet['objectives']['todos']]==[[3767183],[1146551]],'objectives')
    require([(s['seq'],s['type']) for s in q['steps']]==[(0,'accept'),(1,'talk'),(255,'report')],'existing quest')
    for step in q['steps']:
        npc,=step['targetEnpc']
        actor,site=(1002934,3767183) if step['seq']==1 else (1000590,1146551)
        require((npc['territoryId'],npc['enpcBaseId'],npc['levelRow'])==(153,actor,site),'actor and site')
        placed,=[p for p in layout['npcs'] if p['instanceId']==site and p['enpcBaseId']==actor]
        require(max(abs(x-y) for x,y in zip(npc['position'],placed['position']))<.01,'coordinates')
    require(any(p['enpcBaseId']==1002935 and p['instanceId']==3767199 for p in layout['npcs']),'bystander')
    require([(it['sequence'],it['actor']['id'],[s['scene'] for s in it['scenes']]) for it in doc['interactions']]==
            [(0,1000590,[0,1]),(1,1002934,[2]),(1,1002934,[3]),(1,1002935,[4]),(255,1000590,[5]),
             (255,1002935,[6])],'interaction map')
    scenes={s['scene']:s['steps'] for s in script['scenes']}
    require(any(x['method']=='CancelEventScene' and x['condition']=='p1:IsQuestAccepted(QST_ACCEPT_CHECK) == true'
                for x in scenes[0]),'original quest conflict')
    require(any(x['method']=='Inventory' and x['args']==[True] for x in scenes[2]) and
            any(x['method']=='WalkOut' for x in scenes[3]) and any(x['method']=='QuestReward' for x in scenes[5]),
            'inventory, departure and reward')
    usable=script['hooks']['IsEventItemUsable']['steps']
    require([x['args'] for x in usable]==[[True],[False],[]] and usable[0]['condition']==
            'p1:GetQuestSequence(p0:GetQuestId()) == SEQ_1 and p2:GetBaseId() == ACTOR1 and p3 == ITEM0',
            'only the drunk accepts the bucket')
    items=script['hooks']['GetEventItems']['steps']
    require(items[1]['condition'].endswith('== SEQ_1') and
            items[1]['args']==[dict(define='ITEM0'),dict(expr='p1:GetQuestUI8BH(p0:GetQuestId())'),True],
            'usable bucket counter')
    require([(s['seq'],i['eventItemId'],i['var']) for s in variables['seqs'] for i in s.get('items',[])]==
            [(0,2003006,'UI8BH'),(1,2003006,'UI8BH')],'bucket only before use')
    require(q['rewards']['gil']==1109 and not q['rewards']['optionalItems'] and
            [(i['itemId'],i['count']) for i in q['rewards']['items']]==[(4772,1)],'ordinary egg reward')


def check_trades(quests,variables):
    # The decoded function returns a single indexed trade row. A list of event
    # items carried during the same step is not an instruction to consume all.
    trades={
        69396:[('SEQ_2','ACTOR2',1001208,'ITEM1',2003007,1),('SEQ_FINISH','ACTOR5',1006193,'ITEM0',2003008,1)],
        69397:[('SEQ_FINISH','ACTOR0',1006193,'ITEM0',2003009,3)],
        66273:[('SEQ_FINISH','ACTOR1',1000590,'ITEM0',2000594,1)]}
    prior=69395
    for qid,expected in trades.items():
        require(quests[qid]['requirements']['previous']==[prior],'next quest '+str(qid))
        prior=qid
        script=read(f'../../story/scenes/{qid}.json')
        hook='GetNpcTradeItemInfo' if qid==66273 else 'getNpcTradeItemInfo'
        rows=[r for r in script['hooks'][hook]['steps'] if r['args']]
        require(len(rows)==len(expected),'trade row count')
        for row,(seq,actor,npc,item,iid,qty) in zip(rows,expected):
            require(row['condition'].endswith(f'p2 == {seq} and p3 == {actor}') and
                    script['defines'][actor]['value']==npc and script['defines'][item]['value']==iid,'trade target')
            args='{1={1='+item+', 2='+str(qty)+', 3=false, 4=0, 5=0, 6=0, 7=0, 8=0}}[p1]'
            require(row['args']==[dict(expr=args)],'item and quantity '+str(qid))
    require([(s['seq'],[(i['eventItemId'],i['var']) for i in s['items']]) for s in variables[69396]['seqs']]==
            [(0,[(2003008,'UI8BH')]),(1,[(2003007,'UI8BH'),(2003008,'UI8BL')]),
             (2,[(2003007,'UI8BH'),(2003008,'UI8BL')]),(3,[(2003008,'UI8BH')]),
             (4,[(2003008,'UI8BH')]),(255,[(2003008,'UI8BH')])],'earring moves between counters')


def check_tc(folder):
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parents[4]/'tools/store'))
    from exdio import Exh,load_page,read_col
    h=Exh('EventItem',folder)
    # Physical column numbers. Field labels follow the offset order in
    # work/lane-leves/schemas/EventItem.yml, not the original EXH column order.
    columns=[14,11,12,15]
    require([h.cols[i] for i in columns]==[(7,20),(5,26),(3,28),(3,30)],'TC EventItem layout')
    expected={2003006:(69395,1,1,3),2003007:(69396,0,1,0),
              2003008:(69396,0,1,0),2003009:(69397,0,3,0)}
    found={k:tuple(read_col(h,body,i) for i in columns)
           for k,_,_,_,body in load_page('EventItem',2000000,root=folder)[3] if k in expected}
    require(found==expected,'TC EventItem Quest/Action/StackSize/CastTime')
    print('PASS TC EventItem rows 2003006..9. CastTime raw 3 for bucket. Client use message OPEN.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true',help='validate only (default)')
    parser.add_argument('--tc-exd',type=Path,help='optional local TC named_tables/exd folder')
    args=parser.parse_args()
    if args.tc_exd:
        check_tc(args.tc_exd)
    quests={q['questId']:q for q in read('playable.json')['quests']}
    variables={v['questId']:v for v in read('quest-vars.json')['quests']}
    check_tavern(quests[69395],variables[69395])
    check_trades(quests,variables)
    print('PASS 69395: legacy 66262, UI8BH 2003006 on 1002934@3767183, 2 then 3, report 5')
    print('PASS decoded trades: 69396 egg 2003007 x1 then earring 2003008 x1, 69397 x3, 66273 x1')
