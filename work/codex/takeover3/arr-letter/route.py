"""Rebuild opt-in 66280 and 66282 from local sylph and Sands evidence."""
import argparse
from math import dist
import json
from pathlib import Path

QUESTS=Path(__file__).resolve().parents[4]/'data/original-client/quests'


def read(path):
    return json.loads((QUESTS/path).read_bytes())


def require(ok,label):
    if not ok:
        raise ValueError('letter: '+label)


def lookout(q,script,sheet):
    step=q['steps'][1]
    require([script['defines'][k]['value'] for k in ('ACTOR1','EOBJECT0','EVENTRANGE0','ITEM0','ACTOR5')]==
            [5010000,2001957,4323294,2000596,1000168],'actors')
    scenes={s['scene']:s['steps'] for s in script['scenes']}
    require([v['cutsceneIds'] for v in scenes[1] if v['method']=='PlayCutScene']==[[242]] and
            all([v['method'] for v in scenes[n]]==['return'] for n in (2,4,5,6,9,10,11)) and
            {'PlayLandscopeCamera','SystemTalk'}.issubset({v['method'] for v in scenes[3]}),'lookout scene')
    ring=step['eventRange']
    require(step['type']=='use-emote' and step['emoteIds']==[22] and
            (ring['territoryId'],ring['type'],ring['levelRow'],ring['listenerRow'])==(152,49,4323294,1) and
            ring['position']==[190.58,9.379,187.755] and ring['radius']==1 and
            sheet['objectives']['sequences'][0]['listeners'][1]['id']==5010000,'range')
    obj,=step['targetEobj']
    row,=[r for r in read('../npcs/152.json')['eobjs'] if r['instanceId']==4269047 and r['eobjBaseId']==2001957]
    require((obj['territoryId'],obj['levelRow'],obj['eobjId'])==(152,4269047,2001957) and
            row['layer']=='QST_GaiUsa402' and dist(row['position'],obj['position'])<.01 and
            dist(row['position'],ring['position'])<ring['radius'],'marker')
    obj.update(layoutInstanceId=row['instanceId'],position=row['position'],yaw=row['yaw'],layer=row['layer'],
               evidence='client-layout')
    step.update(type='station-proof')
    item,=[r for r in script['hooks']['GetNpcTradeItemInfo']['steps'] if r['args']]
    require(item['condition'].endswith('p2 == SEQ_FINISH and p3 == ACTOR5') and
            item['args']==[dict(expr='{1={1=ITEM0, 2=1, 3=false, 4=0, 5=0, 6=0, 7=0, 8=0}}[p1]')] and
            any(v['method']=='NpcTrade' for v in scenes[7]) and
            any(v['method']=='QuestReward' for v in scenes[8]),'letter script')
    rule,=[i for i in q['steps'][-1]['interactions'] if i['actorId']==1000168]
    trade,=rule['tradeItems']
    gate=rule['playPlan'][1]
    require(rule['confidence']=='e27-inferred' and rule['handsOverItems'] and
            (trade['eventItemId'],trade['count'])==(2000596,1) and gate['playAfter']==7 and
            (gate['when']['returnIndex'],gate['when']['op'],gate['when']['value'])==(0,'==',1),'letter receipt')
    variables,=[v for v in read('quest-vars.json')['quests'] if v['questId']==66280]
    slot,=[x for v in variables['seqs'] if v['seq']==255 for x in v['items']]
    require((slot['eventItemId'],slot['var'],slot['seed'])==(2000596,'UI8BH',1),'letter seed')


def sands(q,script,sheet):
    step=q['steps'][2]
    rule,=step['interactions']
    scenes={s['scene']:s['steps'] for s in script['scenes']}
    listener,=sheet['objectives']['sequences'][1]['listeners']
    require(step['type']=='enter-area' and rule['territoryTypeId']==script['defines']['TERRITORYTYPE0']['value']==212
            and rule['actorId'] is None and listener['id']==5020000 and
            [s['cutsceneIds'] for s in scenes[3] if s['method']=='PlayCutScene']==[[96]] and
            any(s['method']=='QuestReward' for s in scenes[4]),'Sands entry')
    rule.update(actorId=5020000)
    step.update(type='station-proof',arrivalTerritory=212)
    nxt=read('../../story/msq/quests/66283.json')
    require([v['id'] for v in nxt['requirements']['previousQuests']]==[66282] and
            [(v['id'],v['placement']['territoryId'],v['placement']['levelId']) for v in (nxt['issuer'],nxt['target'])]
            ==[(1006688,212,4259223),(1006196,145,4250571)],'66283 handoff')


def build():
    result={}
    for qid,prev,items,route in [
        (66280,66279,[],[(0,1000580,152,1146516,[0,1]),(1,2001957,152,4269047,[3]),(255,1000168,132,1141151,[7,8])]),
        (66282,66280,[(30362,33)],[(0,1000168,132,1141151,[0,1]),(1,1003785,140,3985698,[2]),
                                   (2,5020000,212,None,[3]),(255,1006688,212,4259223,[4])])]:
        q=read(f'e27-blk-msq-missing/{qid}.json')
        script=read(f'../../story/scenes/{qid}.json')
        sheet=read(f'../../story/msq/quests/{qid}.json')
        doc=read(f'scenes/{qid}.json')
        require(q['questId']==script['questId']==sheet['id']==doc['questId']==qid and q['level']==24 and
                q['requirements']['previous']==[prev] and len(q['steps'])==len(doc['interactions'])==len(route),'identity')
        for rewards in (q['rewards'],sheet['rewards']):
            require(rewards['gil']==1201 and not rewards['optionalItems'] and
                    [(i['itemId'],i['count']) for i in rewards['items']]==items,'reward')
        (lookout if qid==66280 else sands)(q,script,sheet)
        for step,it,(seq,actor,zone,site,chain) in zip(q['steps'],doc['interactions'],route):
            rule,=[r for r in step['interactions'] if r['actorId']==actor]
            require(step['seq']==it['sequence']==seq and it['actor']['id']==actor and
                    [s['scene'] for s in rule['playPlan']]==chain==[s['scene'] for s in it['scenes']],'scene chain')
            step.update(interactions=[rule])
            if actor<2000000:
                target,=step['targetEnpc']
                placed,=[r for r in read(f'../npcs/{zone}.json')['npcs'] if r['instanceId']==site and r['enpcBaseId']==actor]
                require((target['enpcBaseId'],target['territoryId'],target['levelRow'])==(actor,zone,site) and
                        dist(target['position'],placed['position'])<.01,'NPC')
            if site:
                rule['placement']=it['placement']=dict(territoryId=zone,levelRow=site)
            else:
                it['arrivalTerritory']=zone
            if step['type']=='station-proof':
                rule['completesStep']=False
                it['nextSequenceOnComplete']=None
            it['stepType']=step['type']
            for key in ('trigger','playPlan','tradeItems','confidence','completesStep'):
                it[key]=rule[key]
        q.pop('e27')
        note=('OPEN: range shape, emote event owner and camera timing.' if qid==66280 else
              'OPEN: automatic entry timing and cutscene 96 response.')
        q.update(gates=[],capabilities=[],sceneMapFile=f'trial/scenes/{qid}.json',
                 trial=dict(switch='OF_SYLPH_LETTER',requires='OF_QUEST_TRIAL=66280,66282',source='e27-blk-msq-missing',
                            unverified=[note]))
        doc.update(override='Trial. Station evidence required. '+note)
        doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True)
        result[f'trial/{qid}.json']=q
        result[f'trial/scenes/{qid}.json']=doc
    return result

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
    print('PASS 66280 lookout and letter, 66282 arrival and tickets, 66283 handoff. Live OPEN.')
