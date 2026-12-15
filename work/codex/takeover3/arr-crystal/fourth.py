"""Opt-in 65589. No arguments verifies the trial in memory."""
import argparse
import json
from math import dist
from pathlib import Path

QUESTS = Path(__file__).resolve().parents[4] / 'data/original-client/quests'


def read(name):
    return json.loads((QUESTS / name).read_bytes())


def require(ok, what):
    if not ok:
        raise ValueError('65589: ' + what)


def build():
    q=read('e27-gap-data-3/65589.json')
    doc=read('scenes/65589.json')
    sheet=read('../../story/msq/quests/65589.json')
    lua=read('../../story/scenes/65589.json')
    require(sheet['id']==lua['questId']==doc['questId']==q['questId']==65589 and q['level']==50 and
            q['requirements']['previous']==[65588] and
            [v['id'] for v in read('../../story/msq/quests/65590.json')['requirements']['previousQuests']]==[65589],
            'handoff')
    for rew in (q['rewards'],sheet['rewards']):
        require(rew['gil']==2000 and rew['expFactor']==20 and not rew['items'] and
                [(r['itemId'],r['count']) for r in rew['optionalItems']]==[(7322,1),(7332,1),(7342,1),(5825,2)],
                'reward choices')
    scenes={r['scene']:r['steps'] for r in lua['scenes']}
    steps={s['seq']:s for s in q['steps']}
    require(list(steps)==doc['sequences']==[0,1,2,3,4,5,255],'route')
    defs={k:v.get('value') for k,v in lua['defines'].items()}
    hooks=lua['hooks']
    todo=hooks['GetTodoArgs']['steps']
    require(todo[3]['args']==[0,0] and todo[4]['args']==[{'expr':'p1:GetQuestUI8AH(p0:GetQuestId())'},3],
            'rescue hidden count and three diversion sites')
    require(all('GetQuestUI8AL' in s.get('condition','') and '< 3' in s['condition'] for s in scenes[11][:-1])
            and scenes[11][-1]['method']=='return','early rescue refusal')
    for method,index in [('QuestOffer',0),('QuestAccepted',1),('QuestReward',40),('QuestCompleted',40)]:
        require([i for i,v in scenes.items() if any(s['method']==method for s in v)]==[index],method)
    for i,key in [(1,'ILBERD'),(2,'ALPHINAUD'),(4,'ALIANNE'),(12,'RHESHPOLAALI'),(39,'ALIANNE'),(40,'ALPHINAUD')]:
        require(any(v.get('speakerKey')==key for v in scenes[i]),'speaker')
    groups=[(3,5045803,10,[5045805,5045806,5045807]),
            (4,5045922,17,[5045957,5045960,5045961]),
            (4,5046024,21,[5046029,5046030,5046031]),
            (4,5046034,25,[5046037,5046039,5046040,5046042,5046043])]
    ids=[k for _,_,_,keys in groups for k in keys]
    require([defs[f'ENEMY{i}'] for i in range(14)]==ids and len(set(ids))==14,'enemy slots')
    for seq,expected in [(3,['EVENTRANGE0','ACTOR7','ENEMY0','ENEMY1','ENEMY2']),
                         (4,['EVENTRANGE1','ENEMY3','ENEMY4','ENEMY5','EVENTRANGE2','ENEMY6','ENEMY7','ENEMY8',
                             'EVENTRANGE3','ENEMY9','ENEMY10','ENEMY11','ENEMY12','ENEMY13'])]:
        listeners=[s['condition'].split()[-1] for s in hooks['IsAcceptEvent']['steps']
                   if s['args']==[True] and f'== SEQ_{seq} and' in s.get('condition','')]
        require(listeners[:len(expected)]==expected,'listener order')
    spawns=read('../spawns/156.json')
    levels={v['levelRowId']:v for v in spawns['separate']['levelSheet'] if v['levelRowId'] in ids}
    rings=[v for v in read('range-triggers.json')['rows'] if v['questId']==65589]
    require(len(rings)==4 and len(levels)==14,'range and placement count')
    # Never zip original sequence 4 kills to the targets. Same-base rows in that array reuse the first slot.
    rows=steps[4].pop('e27EnemyRows')
    require([r['levelRow'] for r in rows]==ids[3:],'unique fourth-stage rows')
    byid={r['levelRow']:r for r in rows}
    for v in steps[3]['kills']:
        p=v['eventEnemy']['placement']
        byid[p['levelId']]=p
    names={55:1809,61:1810,62:1811,63:1812,64:1813,3566:3179}
    resolved,=[r for r in q['e27']['resolved'] if r['bnpcBaseId']==3566]
    require(resolved['bnpcNameId']==3179 and resolved['label']=='INFERRED','community candidate')
    observations={5045957:212305,5046029:561830,5046030:561828}
    targets={}
    for seq in (3,4):
        objective=sheet['objectives']['todos'][seq-1]
        slots=[v for v in objective['targets'] if v['kind']=='BNpcBase']
        require(objective['qty']==3 and [v['layoutInstanceId'] for v in slots]==(ids[:3] if seq==3 else ids[3:]),
                'target membership')
        targets.update({v['layoutInstanceId']:v['id'] for v in slots})
        steps[seq].update(type='station-proof',kills=[],targetEobj=[],interactions=[],scenes=[])
    summaries={it['headScene']:it for it in doc['interactions']}
    active=[]
    enemies=[]
    for i,(seq,trigger,head,keys) in enumerate(groups):
        ring,=[r for r in rings if r['levelRow']==trigger]
        require((ring['seq'],ring['territory'],ring['layer'],ring['eventType'],ring['shape'],ring['serverEffect'])==
                (seq,156,'QST_GaiUse402',10,'cylinder','none') and ring['levelRow']==defs[f'EVENTRANGE{i}']
                and ring['levelRadius']==ring['matrix'][0]==ring['matrix'][10]==6 and
                dist(ring['centre'],ring['matrix'][12:15])<.01,'range')
        if seq==3:
            steps[seq]['eventRange']=ring
        else:
            steps[seq].setdefault('eventRanges',[]).append(ring)
        msg,ret=scenes[head]
        require(msg['method']=='LogMessage' and msg['args']==[dict(define='LOG_MSG_EVENT_POP_MESSAGE')] and
                'IsBattleNpcOwner' in msg['condition'] and 'IsBattleNpcTriggerOwner' in msg['condition'] and
                ret['method']=='return' and ret['args']==[],'warning')
        it=summaries[head]
        it.update(actor=dict(id=trigger,define=f'EVENTRANGE{i}',name=None,listenerKind='area'),
                  stepType='station-proof',trigger='area-enter',confidence='e27-inferred',completesStep=False,
                  placement=dict(territoryId=156,levelRow=trigger),basis=['INFERRED range listener and warning order'])
        steps[seq]['interactions'].append(dict(actorId=trigger,actorName=None,headScene=head,**{
            k:it[k] for k in ('trigger','confidence','completesStep','playPlan','placement','hasCutscene',
                              'handsOverItems','tradeItems','startsQuestBattle')}))
        active.append(it)
        for key in keys:
            row,p=byid[key],levels[key]
            base=targets[key]
            require(base==row['object']==p['bnpcBase']['value'] and row['territoryId']==156 and
                    row['mapId']==25 and dist(row['position'],p['position'])<.01 and
                    row['radius']==p['radius'] and row.get('type',row.get('levelType'))==9,'placement')
            nid=names[base]
            if base==3566:
                obs,=row['observationsWithinRadius']
                require(obs['line']==observations[key] and obs['nid']==3179 and
                        dist(obs['position'],row['position'])<=row['radius'] and p['bnpcName']['id'] is None,
                        'unconfirmed community name')
                name=resolved['name']
                basis=f"INFERRED community observation line {obs['line']}, distance {obs['distance']} m. Not TC verified."
            else:
                g,=[v for v in spawns['ambient'] if v['groupKey']==f'156.ambient.{nid}.{base}']
                require(g['bnpcBase']['value']==base and g['bnpcName']['id']['value']==nid,'ambient candidate')
                name=g['bnpcName']['tcName']['value']
                basis='INFERRED same territory ambient candidate '+g['groupKey']
            placement=dict(levelId=key,territoryId=156,mapId=25,position=row['position'],yaw=p['yaw'],
                           radius=p['radius'],levelType=9,object=base,eventId=p['eventIdRaw'])
            enemies.append(dict(seq=seq,rangeLevelRow=trigger,bnpcBaseId=base,bnpcNameId=nid,name=name,level=50,
                                nameEvidence=basis,qty=1,qtySource='one unique placement',counter=None,todoIndex=seq-1,
                                eventEnemy=dict(levelRow=key,placement=placement,evidence='TC Level and Lua slot')))
    layouts={z:read(f'../npcs/{z}.json')['npcs'] for z in (130,351,156)}
    for seq,head,aid,key,zone in [(0,0,1009961,5046210,130),(1,2,1010078,5033980,351),
                                 (2,4,1009962,5045511,156),(3,12,1009966,5045552,156),
                                 (5,39,1009112,5404448,156),(255,40,1010078,5033980,351)]:
        st=steps[seq]
        npc,=st['targetEnpc']
        row,=[v for v in layouts[zone] if v['instanceId']==key and v['enpcBaseId']==aid]
        require((npc['enpcBaseId'],npc['levelRow'],npc['territoryId'])==(aid,key,zone) and
                dist(npc['position'],row['position'])<.01,'npc')
        it=summaries[head]
        if seq==3:
            require(it['actor']['id']==2004643 and summaries[11]['actor']['id']==aid==defs['ACTOR7'],'rescue slot')
            it.update(actor=summaries[11]['actor'],trigger='talk',stepType='station-proof',confidence='join',
                      completesStep=True,nextSequenceOnComplete=4,basis=['INFERRED post-kill rescue dialogue'])
            rule=dict(actorId=aid,actorName=npc['name'],headScene=head,**{
                k:it[k] for k in ('trigger','confidence','completesStep','playPlan','hasCutscene','handsOverItems',
                                  'tradeItems','startsQuestBattle')})
            st['interactions'].append(rule)
        else:
            rule,=[v for v in st['interactions'] if v['headScene']==head]
            st['interactions']=[rule]
            if seq==2:
                slot,=[v for v in doc['noScene'] if v['actor']['id']==aid]
                require(slot['e25cCandidate']['headScene']==4 and it['actor']['id']==1009963,'Alianne slot')
                doc['noScene'].remove(slot)
                it.update(actor=slot['actor'],completesStep=True,nextSequenceOnComplete=3,
                          confidence=rule['confidence'],basis=rule['e27']['basis'])
        require(rule['actorId']==it['actor']['id']==aid and rule['completesStep'] and
                rule['playPlan']==it['playPlan'] and [v['scene'] for v in it['playPlan']]==([0,1] if seq==0 else [head]),
                'scene contract')
        it['placement']=rule['placement']=dict(territoryId=zone,levelRow=key)
        active.append(it)
    doc['interactions']=sorted(active,key=lambda v:v['headScene'])
    roles={v['scene']:v['role'] for v in doc['unusedScenes']}
    roles.update({s['scene']:s['role'] for it in summaries.values() for s in it['scenes']})
    used={s['scene'] for it in active for s in it['scenes']}
    doc['unusedScenes']=[dict(scene=i,role=roles[i]) for i in sorted(scenes) if i not in used]
    doc['noScene']=[r for r in doc['noScene'] if r['sequence'] not in (3,4)]
    q.pop('e27',None)
    q.update(sceneMapFile='trial/scenes/65589.json',gates=[],capabilities=[],sceneDispatch='inferred',
             trial=dict(switch='OF_FOURTH',requires='OF_QUEST_TRIAL=65589',eventEnemies=enemies,
                        source='TC quest targets, Lua, ranges, Level placements, e27-gap-data-3 and ambient candidates',
                        contract=['UI8AL counts 3 rescue defeats before scene 12. Scene 11 is refusal only.',
                                  'UI8AH counts complete sites, not individual enemies. Groups 3/3/5 in any order.'],
                        unverified=['3566 to 3179 inferred from three community observations within 6 m. Not TC verified.',
                                    'Other names are same-base ambient candidates. Level 50 and wave timing inferred.',
                                    'Warning and rescue scene assignment and fades in 2, 12 and 40 require live checks.']))
    doc.update(override='Trial only. Require rescue before diversion. Range warnings grant no progress.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True,stepsWithOrderDpOnly=[],stepsWithoutMapping=[])
    return {'trial/65589.json':q,'trial/scenes/65589.json':doc}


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
    print('PASS 65589: rescue, 3 diversion sites, 14 unique placements and 4 reward options. Live OPEN.')
