"""65954 static offline candidate. No arguments checks only the source evidence."""
import argparse
import json
from math import dist
from pathlib import Path

QUESTS=Path(__file__).resolve().parents[4] / 'data/original-client/quests'


def read(name):
    return json.loads((QUESTS/name).read_bytes())


def require(ok, what):
    if not ok:
        raise ValueError('65954: '+what)


def build():
    q=read('e27-gap-cap-1/65954.json')
    doc=read('scenes/65954.json')
    sheet=read('../../story/msq/quests/65954.json')
    lua=read('../../story/scenes/65954.json')
    raw,=[v['listenerParamsRaw'] for v in read('msq-arr.json')['quests'] if v['questId']==65954]
    require(q['questId']==sheet['id']==doc['questId']==lua['questId']==65954 and q['level']==50 and
            q['requirements']['previous']==[i['id'] for i in sheet['requirements']['previousQuests']]==[65927]
            and q['requirements']['categoryId']==142,'handoff')
    for r in (q['rewards'],sheet['rewards']):
        require(r['gil']==2000 and r['expFactor']==20 and not r['items'] and not r['optionalItems'],'reward')
    defs={k:v.get('value') for k,v in lua['defines'].items()}
    scenes={r['scene']:r['steps'] for r in lua['scenes']}
    steps={r['seq']:r for r in q['steps']}
    require(list(steps)==doc['sequences']==[0,1,2,3,4,5,255],'steps')
    for method,idx in [('QuestOffer',0),('QuestAccepted',1),('QuestReward',52),('QuestCompleted',52)]:
        require([i for i,v in scenes.items() if any(t['method']==method for t in v)]==[idx],method)
    require([v['args'] for v in scenes[0] if v['method']=='return']==[[1],[0],[]] and
            all([v['args'] for v in scenes[i] if v['method']=='return']==[[]] for i in (1,2,6,8)),'responses')
    require([v['method'] for v in scenes[6] if v['method'] in ('FadeIn','FadeOut')]==['FadeIn','FadeOut'],'fade')
    require([r['id'] for r in read('../../story/msq/quests/70127.json')['requirements']['previousQuests']]==[65954],
            'next quest')
    layouts={z:read(f'../npcs/{z}.json') for z in (156,131,155)}
    listeners={v['seq']:v['listeners'] for v in sheet['objectives']['sequences']}
    q.pop('e27gc1')
    levels=read('../spawns/155.json')['separate']['levelSheet']
    rings={r['seq']:r for r in read('range-triggers.json')['rows'] if r['questId']==65954}
    todos={t['completesSeq']:t for t in sheet['objectives']['todos']}
    enemies=[]
    groups=[[(5607264,387,637),(5607265,387,637),(5607266,387,637),
             (5607269,3659,3339),(5607271,3659,3339),(5607272,3659,3339)],
            [(5607212,398,1849),(5607213,398,1849),(5607214,398,1849),
             (5607215,398,1849),(5607216,398,1849),(5607217,3658,3337)]]
    for i,group in enumerate(groups):
        seq=i+4
        st=steps[seq]
        ring=rings[seq]
        trigger=raw[7+18*i]
        require(ring['levelRow']==defs[f'EVENTRANGE{i}']==trigger['conditionValue']==[5607357,5607356][i] and
                (trigger['listener'],trigger['conditionType'],trigger['actorSpawnSeq'])==(5000000,3,seq)
                and (ring['territory'],ring['shape'],ring['eventType'],ring['layer'])==(155,'cylinder',10,'QST_GaiUse606'),'range')
        obj=defs[f'EOBJECT{i}']
        marker,=[v for v in layouts[155]['eobjs'] if v['eobjBaseId']==obj and v['layer']==ring['layer']]
        require(marker['instanceId']==[5607273,5607211][i] and dist(marker['position'],ring['centre'])<.05 and
                [v['id'] for v in listeners[seq] if v['kind']=='EObj' and v['role']=='present']==[obj] and
                raw[14+18*i]['listener']==obj and ring['levelRadius']==6,'scenery on trigger')
        warning=scenes[10+18*i]
        require([v['method'] for v in warning]==['LogMessage','return'] and
                warning[0]['args']==[dict(define='LOG_MSG_EVENT_POP_MESSAGE')] and
                'IsBattleNpcTriggerOwner' in warning[0]['condition'],'non-progress warning')
        require(todos[seq]['qty']==st['todos'][0]['qty']==6 and st['todos'][0]['counter'] is None and
                lua['hooks']['GetTodoArgs']['steps'][seq]['args']==[0,0],'six separate defeats')
        targets=[v for v in todos[seq]['targets'] if v['kind']=='BNpcBase']
        for j,((key,base,name),target,enemy) in enumerate(zip(group,targets,st['kills'],strict=True)):
            level,=[v for v in levels if v['levelRowId']==key]
            row=raw[8+18*i+j]
            require(key==target['layoutInstanceId']==defs[f'ENEMY{6*i+j}']==row['conditionValue'] and
                    base==row['listener']==target['id']==level['bnpcBase']['value']==enemy['bnpcBaseId']
                    and (row['conditionType'],row['actorSpawnSeq'])==(3,seq) and level['mapId']==53 and
                    name==enemy['bnpcNameId'] and dist(level['position'],ring['centre'])<35,'enemy slot')
            event=enemy['eventEnemy']
            place=event['placement']
            require(place['territoryId']==155 and place['levelType']==9 and place['object']==base,'territory')
            # The gap table reuses the first Level for each base. Bind by individual listener instead.
            first=next(k for k,b,n in group if b==base)
            require(event['levelRow']==place['levelId']==first,'review original slot')
            event.update(levelRow=key,evidence=f'TC listener {8+18*i+j}, ENEMY{6*i+j} and Level {key}')
            place.update(levelId=key,position=level['position'],yaw=level['yaw'],radius=level['radius'])
            enemy.update(seq=seq,rangeLevelRow=ring['levelRow'],level=50,qty=1,
                         qtySource='distinct placement',todoIndex=seq-1,counter=None)
            enemies.append(enemy)
        st.update(type='station-proof',eventRange=ring,kills=[],targetEobj=[],scenes=[],interactions=[])
    require(len({tuple(e['eventEnemy']['placement']['position']) for e in enemies})==12,'distinct spawns')
    active=[]
    roles={s['scene']:s['role'] for r in doc['interactions'] for s in r['scenes']}
    roles.update({v['scene']:v['role'] for v in doc['unusedScenes']})
    for seq,zone,actor,key,head in [(0,156,1010961,5607157,0),(1,131,1009057,4852225,2),
                                    (2,131,1009057,4852225,6),(3,155,1006454,4262396,8),
                                    (255,155,1006454,4262396,52)]:
        layout=layouts[zone]
        st=steps[seq]
        npc,=st['targetEnpc']
        row,=[r for r in layout['npcs'] if r['instanceId']==key and r['enpcBaseId']==actor]
        require((npc['enpcBaseId'],npc['levelRow'],npc['territoryId'])==(actor,key,zone) and
                dist(row['position'],npc['position'])<.01,'npc position')
        if seq:
            require([t['id'] for t in todos[seq]['targets']]==[actor],'objective')
        rule,=[v for v in st['interactions'] if v['actorId']==actor and v['headScene']==head]
        it,=[v for v in doc['interactions'] if v['headScene']==head]
        if seq==2:
            it['scenes'][0]['fadeOutWithoutFadeIn']=True
            it['needsFadeOrZoneMove']=True
        require(it['sequence']==seq and it['actor']['id']==actor and it['completesStep'] and rule['completesStep']
                and it['playPlan']==rule['playPlan'] and [x['scene'] for x in rule['playPlan']]==([0,1] if seq==0 else [head]),'plan')
        rule['placement']=it['placement']=dict(territoryId=zone,levelRow=key)
        st['interactions']=[rule]
        st['scenes']=[{k:v[k] for k in ('scene','offer','accepted','reward','completed')} for v in it['scenes']]
        active.append(it)
    used={s['scene'] for it in active for s in it['scenes']}
    doc.update(interactions=active,unusedScenes=[dict(scene=i,role=roles[i]) for i in sorted(scenes) if i not in used],
               override='Trial only. Scenes 10 and 28 are ownership warnings, not completion events.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True,stepsWithoutMapping=[],stepsWithOrderDpOnly=[])
    q.update(sceneMapFile='trial/scenes/65954.json',gates=[],capabilities=[],sceneDispatch='inferred',
             trial=dict(switch='OF_CROSSROADS',requires='OF_QUEST_TRIAL=65954',eventEnemies=enemies,
                        source='TC listeners, objectives, Lua defines, layouts and e27-gap-cap-1',
                        contract=['Each range triggers six independent enemy slots. EObjects are present only.'],
                        unverified=['Names and levels inferred. Verify spawn timing, scene 6 fade and report return.']))
    return {'trial/65954.json':q,'trial/scenes/65954.json':doc}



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
    print('PASS 65954: two ranges, twelve independent placements. Live OPEN.')
