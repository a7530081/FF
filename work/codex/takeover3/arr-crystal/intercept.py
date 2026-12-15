"""65904 static offline candidate. No arguments checks only the source evidence."""
import argparse
import json
from math import dist
from pathlib import Path

QUESTS=Path(__file__).resolve().parents[4] / 'data/original-client/quests'


def read(name):
    return json.loads((QUESTS/name).read_bytes())


def require(ok, what):
    if not ok:
        raise ValueError('65904: '+what)


def build():
    q=read('e27-gap-data-6/65904.json')['definition']
    doc=read('scenes/65904.json')
    sheet=read('../../story/msq/quests/65904.json')
    lua=read('../../story/scenes/65904.json')
    raw,=[v['listenerParamsRaw'] for v in read('msq-arr.json')['quests'] if v['questId']==65904]
    require(q['questId']==sheet['id']==doc['questId']==lua['questId']==65904 and q['level']==50 and
            q['requirements']['previous']==[i['id'] for i in sheet['requirements']['previousQuests']]==[69424]
            and q['requirements']['categoryId']==142,'handoff')
    for r in (q['rewards'],sheet['rewards']):
        require(r['gil']==758 and r['expFactor']==20 and not r['items'] and not r['optionalItems'],'reward')
    defs={k:v.get('value') for k,v in lua['defines'].items()}
    scenes={r['scene']:r['steps'] for r in lua['scenes']}
    steps={r['seq']:r for r in q['steps']}
    require(list(steps)==doc['sequences']==[0,1,2,3,4,5,255],'steps')
    for method,idx in [('QuestOffer',0),('QuestAccepted',1),('QuestReward',37),('QuestCompleted',37)]:
        require([i for i,v in scenes.items() if any(t['method']==method for t in v)]==[idx],method)
    require([v['args'] for v in scenes[0] if v['method']=='return']==[[1],[0],[]] and
            all([v['args'] for v in scenes[i] if v['method']=='return']==[[]] for i in (1,9,17,33)),'responses')
    require([v['method'] for v in scenes[9] if v['method'] in ('FadeIn','FadeOut')]==['FadeIn','FadeOut'],'fade')
    require([v['textKey'] for v in scenes[17] if v['method']=='Talk']==
            [f'TEXT_GAIUSE506_00368_YUYUHASE_000_05{i}' for i in range(4)] and
            any('MOENBRYDA' in v.get('textKey','') for v in scenes[16]),'dialogue roles')
    layout=read('../npcs/147.json')
    levels=read('../spawns/147.json')['separate']['levelSheet']
    rings={r['seq']:r for r in read('range-triggers.json')['rows'] if r['questId']==65904}
    todos={t['completesSeq']:t for t in sheet['objectives']['todos']}
    enemies=[]
    groups=[[(5589314,55,53),(5589315,3566,3118),(5589318,64,61)],
            [(5589325,62,59),(5589332,3566,3118),(5654263,3657,3335)]]
    for i,group in enumerate(groups):
        seq=i+3
        st=steps[seq]
        ring=rings[seq]
        trigger=raw[19+6*i]
        require(ring['levelRow']==defs[f'EVENTRANGE{i}']==trigger['conditionValue']==[5584274,5584276][i] and
                (trigger['listener'],trigger['conditionType'],trigger['actorSpawnSeq'])==(5000000,3,seq)
                and (ring['territory'],ring['shape'],ring['eventType'],ring['layer'])==(147,'cylinder',10,'QST_GaiUse506'),'range')
        warning=scenes[21+6*i]
        require([v['method'] for v in warning]==['LogMessage','return'] and
                warning[0]['args']==[dict(define='LOG_MSG_EVENT_POP_MESSAGE')] and
                'IsBattleNpcTriggerOwner' in warning[0]['condition'],'non-progress warning')
        require(todos[seq]['qty']==st['todos'][0]['qty']==3 and st['todos'][0]['counter'] is None and
                lua['hooks']['GetTodoArgs']['steps'][seq]['args']==[0,0],'three separate defeats')
        targets=[v for v in todos[seq]['targets'] if v['kind']=='BNpcBase']
        for j,((key,base,name),target,enemy) in enumerate(zip(group,targets,st['kills'],strict=True)):
            level,=[v for v in levels if v['levelRowId']==key]
            row=raw[20+6*i+j]
            require(key==target['layoutInstanceId']==defs[f'ENEMY{3*i+j}']==row['conditionValue'] and
                    base==row['listener']==target['id']==level['bnpcBase']['value']==enemy['bnpcBaseId']
                    and (row['conditionType'],row['actorSpawnSeq'])==(3,seq) and level['mapId']==24 and
                    name==enemy['bnpcNameId'] and dist(level['position'],ring['centre'])<7,'enemy slot')
            event=enemy['eventEnemy']
            place=event['placement']
            require(place['territoryId']==147 and place['levelType']==9 and place['object']==base,'territory')
            if key==5589332:
                # The gap definition copied the first 3566. Its name is a hypothesis only.
                require(event['levelRow']==place['levelId']==5589315,'review corrected source')
                event.update(levelRow=key,evidence='TC listener 27, ENEMY4, Level 5589332 and objective 3')
                place.update(levelId=key,position=level['position'],yaw=level['yaw'],radius=level['radius'])
                enemy['nameEvidence']='INFERRED same base as ENEMY1. No direct name observation here.'
            require(event['levelRow']==place['levelId']==key and dist(place['position'],level['position'])<.01 and
                    abs(place['yaw']-level['yaw'])<.001,'enemy layout')
            enemy.update(seq=seq,rangeLevelRow=ring['levelRow'],level=50,qty=1,
                         qtySource='distinct placement',todoIndex=seq-1,counter=None)
            enemies.append(enemy)
        st.update(type='station-proof',eventRange=ring,kills=[],targetEobj=[],scenes=[],interactions=[])
    active=[]
    roles={s['scene']:s['role'] for r in doc['interactions'] for s in r['scenes']}
    roles.update({v['scene']:v['role'] for v in doc['unusedScenes']})
    for seq,actor,key,head in [(0,1006646,4269938,0),(1,1010924,5580234,9),(2,1010867,5579277,17),
                               (5,1010876,5580254,33),(255,1006646,4269938,37)]:
        st=steps[seq]
        npc,=st['targetEnpc']
        row,=[r for r in layout['npcs'] if r['instanceId']==key and r['enpcBaseId']==actor]
        require((npc['enpcBaseId'],npc['levelRow'],npc['territoryId'])==(actor,key,147) and
                dist(row['position'],npc['position'])<.01,'npc position')
        if seq:
            require([t['id'] for t in todos[seq]['targets']]==[actor],'objective')
        rule,=[v for v in st['interactions'] if v['actorId']==actor and v['headScene']==head]
        it,=[v for v in doc['interactions'] if v['headScene']==head]
        if seq==2:
            require(raw[15]['listener']==defs['ACTOR8']==actor and raw[15]['actorSpawnSeq']==seq and
                    it['scenes'][0]['speakers']==['YUYUHASE'],'scene 17 speaker')
            it.pop('e25cCandidate',None)
            it.update(actor=dict(id=actor,define='ACTOR8',name=npc['name'],listenerKind='npc',listenerRow=15,condition=[0,0]),
                      completesStep=True,nextSequenceOnComplete=3,basis=[rule['e27']['basis']])
            it['confidence']=rule['confidence']='e27-inferred'
        if seq==1:
            it['scenes'][0]['fadeOutWithoutFadeIn']=True
            it['needsFadeOrZoneMove']=True
        require(it['sequence']==seq and it['actor']['id']==actor and it['completesStep'] and rule['completesStep']
                and it['playPlan']==rule['playPlan'] and [x['scene'] for x in rule['playPlan']]==([0,1] if seq==0 else [head]),'plan')
        rule['placement']=it['placement']=dict(territoryId=147,levelRow=key)
        st['interactions']=[rule]
        st['scenes']=[{k:v[k] for k in ('scene','offer','accepted','reward','completed')} for v in it['scenes']]
        active.append(it)
    used={s['scene'] for it in active for s in it['scenes']}
    doc.update(interactions=active,unusedScenes=[dict(scene=i,role=roles[i]) for i in sorted(scenes) if i not in used],
               noScene=[r for r in doc['noScene'] if r['sequence']!=2],
               override='Trial only. Scene 17 for ACTOR8. No trigger depends on the two ownership warnings.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True,stepsWithoutMapping=[],stepsWithOrderDpOnly=[])
    q.update(sceneMapFile='trial/scenes/65904.json',gates=[],capabilities=[],sceneDispatch='inferred',
             trial=dict(switch='OF_INTERCEPT',requires='OF_QUEST_TRIAL=65904',eventEnemies=enemies,
                        source='TC listeners, objectives, Lua defines, layouts and e27-gap-data-6',
                        contract=['Each range starts its own three distinct placements. Scenes 21 and 27 are warnings only.'],
                        unverified=['Names and levels inferred. Verify timings, scene 9 fade, scene 17 and report return.']))
    return {'trial/65904.json':q,'trial/scenes/65904.json':doc}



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
    print('PASS 65904: two ranges, six placements, separate 3566 slots. Live OPEN.')
