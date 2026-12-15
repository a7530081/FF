"""Opt-in 65610. No arguments verifies the trial in memory."""
import argparse
import json
from math import dist
from pathlib import Path

QUESTS = Path(__file__).resolve().parents[4] / 'data/original-client/quests'


def read(name):
    return json.loads((QUESTS / name).read_bytes())


def require(ok, what):
    if not ok:
        raise ValueError('65610: ' + what)


def build():
    q=read('e27-blk-msq-missing/65610.json')
    doc=read('scenes/65610.json')
    sheet=read('../../story/msq/quests/65610.json')
    lua=read('../../story/scenes/65610.json')
    require(sheet['id']==lua['questId']==doc['questId']==q['questId']==65610 and q['level']==50 and
            q['requirements']['previous']==[65605] and
            [v['id'] for v in read('../../story/msq/quests/65611.json')['requirements']['previousQuests']]==[65610],
            'handoff')
    for rew in (q['rewards'],sheet['rewards']):
        require(rew['gil']==658 and rew['expFactor']==20 and not rew['items'] and not rew['optionalItems'],'reward')
    scenes={r['scene']:r['steps'] for r in lua['scenes']}
    steps={s['seq']:s for s in q['steps']}
    require(list(steps)==doc['sequences']==[0,1,2,255],'route')
    defs={k:v.get('value') for k,v in lua['defines'].items()}
    hooks=lua['hooks']
    for method,index in [('QuestOffer',0),('QuestAccepted',1),('QuestReward',22),('QuestCompleted',22)]:
        require([i for i,v in scenes.items() if any(s['method']==method for s in v)]==[index],method)
    listeners=[v['condition'].split()[-1] for v in hooks['IsAcceptEvent']['steps'] if v['args']==[True]]
    require(listeners[:6]==['EVENTRANGE0',*[f'ENEMY{i}' for i in range(5)]] and listeners[12]=='EOBJECT1',
            'listener order')
    ring,=[r for r in read('range-triggers.json')['rows'] if r['questId']==65610]
    require((ring['seq'],ring['territory'],ring['layer'],ring['eventType'],ring['shape'],ring['serverEffect'])==
            (1,155,'QST_GaiUse407',10,'cylinder','none') and ring['levelRow']==defs['EVENTRANGE0']==5099943
            and ring['levelRadius']==ring['matrix'][0]==ring['matrix'][10]==5 and
            dist(ring['centre'],ring['matrix'][12:15])<.01,'range')
    layout=read('../npcs/155.json')
    warning,=[v for v in layout['eobjs'] if v['eobjBaseId']==defs['EOBJECT0']==2004894 and
              v['instanceId']==5098972 and v['layer']==ring['layer']]
    require(dist(warning['position'],ring['centre'])<.25,'warning location')
    msg,ret=scenes[2]
    require(msg['method']=='LogMessage' and msg['args']==[dict(define='LOG_MSG_EVENT_POP_MESSAGE')] and
            'IsBattleNpcOwner' in msg['condition'] and 'IsBattleNpcTriggerOwner' in msg['condition'] and
            ret['method']=='return' and ret['args']==[],'warning only')
    todo=sheet['objectives']['todos'][0]
    require(todo['qty']==5 and hooks['GetTodoArgs']['steps'][1]['args']==[0,0],'five placements, no UI count')
    ids=[5034793,5034794,5034795,5034803,5034804]
    bases=[724,726,725,724,725]
    require([defs[f'ENEMY{i}'] for i in range(5)]==ids and
            [(v['layoutInstanceId'],v['id']) for v in todo['targets'] if v['kind']=='BNpcBase']==
            list(zip(ids,bases)),'target groups')
    levels={v['levelRowId']:v for v in read('../spawns/155.json')['separate']['levelSheet'] if v['levelRowId'] in ids}
    refs={v['levelRow']:v for v in q['e27']['resolved'] if v['kind']=='kill-name'}
    observations=[(379838,4.48),(471768,.08),(220888,.07),(379838,3.97),(220804,.04)]
    enemies=steps[1]['kills']
    for i,(key,base,enemy,(line,metres)) in enumerate(zip(ids,bases,enemies,observations,strict=True)):
        level=levels[key]
        event=enemy['eventEnemy']
        place=event['placement']
        require(key==place['levelId']==event['levelRow'] and
                base==level['bnpcBase']['value']==enemy['bnpcBaseId']==place['object'] and
                place['territoryId']==155 and place['levelType']==9 and dist(place['position'],level['position'])<.01,
                'placement')
        ref=refs[key]
        source,=[v['source'] for v in ref['evidence'] if v['label']=='INFERRED']
        require(ref['label']=='INFERRED' and ref['bnpcBaseId']==base and ref['bnpcNameId']==enemy['bnpcNameId']==3182
                and ref['name']==enemy['name']=='憎恨異端者' and f'line {line} ' in source and
                f'base {base}, name id 3182, {metres}m from Level row {key}' in source and metres<=level['radius'],
                'community reference')
        place.update(yaw=level['yaw'])
        enemy.update(seq=1,rangeLevelRow=5099943,wave=1 if i<3 else 2,level=50,qty=1,
                     qtySource='one distinct placement',todoIndex=0,counter=None,
                     nameEvidence=f'INFERRED community line {line}, {metres} m. Not TC verified.'+
                                  (' Shared observation for both 724 slots.' if base==724 else ''))
    steps[1].update(type='station-proof',eventRange=ring,kills=[],targetEobj=[])
    relic,=steps[2]['targetEobj']
    loc,=sheet['objectives']['todos'][1]['levelDetails']
    row,=[v for v in layout['eobjs'] if v['instanceId']==5391928 and v['eobjBaseId']==2005002]
    require(relic['eobjId']==loc['object']==defs['EOBJECT1']==2005002 and relic['levelRow']==loc['levelId']==5391928
            and loc['levelType']==45 and row['layer']==ring['layer'] and dist(row['position'],relic['position'])<.01,
            'relic')
    relic.update(layoutInstanceId=5391928,yaw=row['yaw'],layer=row['layer'],position=row['position'])
    require(len(scenes[19])==1 and scenes[19][0]['method']=='return' and scenes[19][0]['args']==[],'empty handler')
    require(defs['EVENT_ACTION_SEARCH']==1 and defs['ITEM0']==2001470,'search and parchment')
    lookup=read('../../../work/codex/lookups/05-event-actions.json')['declared_parameter_ids']
    search,=[v for v in lookup if v['id']==1]
    action=search['row']
    require(any(v['quest']==65610 and v['symbol']=='EVENT_ACTION_SEARCH' for v in search['uses']) and
            (action['CastTime'],action['StartAnimation'],action['LoopAnimation'],action['EndAnimation'])==
            (2,80,81,82),'search action')
    steps[2].update(eventActionId=1,eventAction=action)
    varsrow,=[v for v in read('quest-vars.json')['quests'] if v['questId']==65610]
    states={v['seq']:v for v in varsrow['seqs']}
    for seq,seed,getter in [(2,None,0),(255,1,1)]:
        item,=states[seq]['items']
        require((item['eventItemId'],item['var'],item['seed'])==(2001470,'UI8BH',seed) and
                hooks['GetEventItems']['steps'][getter]['args']==[dict(define='ITEM0'),
                    dict(expr='p1:GetQuestUI8BH(p0:GetQuestId())'),False],'parchment balance')
    trade=hooks['getNpcTradeItemInfo']['steps'][0]
    require(states[2]['items'][0]['perCredit']==1 and trade['condition'].endswith('SEQ_FINISH and p3 == ACTOR0')
            and trade['args'][0]['expr'].startswith('{1={1=ITEM0, 2=1, 3=false,'),'single parchment')
    require(any(v['method']=='NpcTrade' and v['id']==10 for v in scenes[21]) and
            scenes[21][-2]['condition']=='ret#10 == 1' and scenes[21][-2]['args']==[dict(result=10)]
            and scenes[21][-1]['args']==[] and any(v['method']=='QuestCompleted' and v['condition']=='ret#48'
            for v in scenes[22]) and any(v['method']=='CancelNpcTrade' and v['condition']=='not (ret#48)'
            for v in scenes[22]),'trade and reward guards')
    issuer,=[v for v in layout['npcs'] if v['instanceId']==4261568 and v['enpcBaseId']==1006444]
    for seq,plan in [(0,[0,1]),(1,[2]),(2,[19]),(255,[21,22])]:
        st=steps[seq]
        rule,=[v for v in st['interactions'] if v['headScene']==plan[0]]
        it,=[v for v in doc['interactions'] if v['sequence']==seq and v['headScene']==plan[0]]
        require(it['actor']['id']==rule['actorId'] and rule['playPlan']==it['playPlan']
                and [v['scene'] for v in rule['playPlan']]==plan and rule['completesStep']==it['completesStep']==(seq!=1),
                'scene plan')
        if seq==1:
            key=5099943
            it.update(actor=dict(id=key,define='EVENTRANGE0',name=None,listenerKind='area'),
                      trigger='area-enter',stepType='station-proof',confidence='e27-inferred',
                      basis=['INFERRED warning at EVENTRANGE0'])
            rule.update(actorId=key,trigger='area-enter',confidence='e27-inferred')
        elif seq==2:
            key=5391928
            require(rule['actorId']==2005002,'relic slot')
            rule['confidence']=it['confidence']='e27-inferred'
            it['basis']=['Original order assignment. Scene 19 is an empty handler, not evidence of item ownership.']
        else:
            key=4261568
            npc,=st['targetEnpc']
            require(npc['levelRow']==key and npc['enpcBaseId']==rule['actorId']==1006444 and
                    dist(issuer['position'],npc['position'])<.01,'issuer')
        rule['placement']=it['placement']=dict(territoryId=155,levelRow=key)
        if seq==255:
            when=rule['playPlan'][1]['when']
            require((when['returnIndex'],when['op'],when['value'])==(0,'==',1),'trade confirmation')
            for r in (rule,it):
                slot,=r['tradeItems']
                require(slot['eventItemId']==2001470 and r['handsOverItems'],'trade slot')
                slot['count']=1
            require([v['method'] for v in scenes[22] if v['method'] in ('FadeIn','FadeOut')][-1]=='FadeOut','fade')
            it['scenes'][-1]['fadeOutWithoutFadeIn']=True
            it['needsFadeOrZoneMove']=True
    q.pop('e27',None)
    q.update(sceneMapFile='trial/scenes/65610.json',gates=[],capabilities=[],sceneDispatch='inferred',
             trial=dict(switch='OF_STRIKE',requires='OF_QUEST_TRIAL=65610',eventEnemies=enemies,
                        source='TC quest targets, Lua, Level placements and e27-blk-msq-missing community references',
                        contract=['Scene 2 warns only. Require all five distinct kills before searching the relic.',
                                  'One parchment in UI8BH. Confirm trade 21 then reward 22. Cancellation grants nothing.'],
                        unverified=['Adapted 3+2 waves and level 50. Four community observations for five placements.',
                                    'Name 3182 inferred. Both base 724 points share line 379838, not independent evidence.',
                                    'Scene 19 is empty. Item credit timing, search and scene 22 fade recovery OPEN.']))
    doc.update(override='Trial only. Nameplates and wave timing are inferred. Verify search and handover live.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True,stepsWithOrderDpOnly=[])
    return {'trial/65610.json':q,'trial/scenes/65610.json':doc}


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
    print('PASS 65610: five placements, four name observations, search and guarded trade. Live OPEN.')
