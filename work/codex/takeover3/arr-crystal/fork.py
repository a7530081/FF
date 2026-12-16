"""Offline trial sources for the two branches after 65956. No live registration."""
import argparse
import json
from math import dist
from pathlib import Path

QUESTS = Path(__file__).resolve().parents[4] / 'data/original-client/quests'
PLANS = {
    65957: [1,2,4,6,8,10],
    65958: [1,3,4,None,10,11],
    65959: [1,2,4,5,None,15,16,None,26,27,None,41,42],
    65960: [1,2,4,6],
}


def read(name):
    return json.loads((QUESTS / name).read_bytes())


def require(ok, label):
    if not ok:
        raise ValueError(label)


def build():
    source = {v['questId']: v for v in read('definitions-e25d.json')['quests'] if v['questId'] in PLANS}
    source[65959] = read('e27-gap-data-2/65959.json')['definition']
    actions = {a['id']: a['row'] for a in read('../../../work/codex/lookups/05-event-actions.json')['declared_parameter_ids']}
    layouts = {z: read(f'../npcs/{z}.json') for z in (129,134,137,153,351)}
    levels = {z: read(f'../spawns/{z}.json')['separate']['levelSheet'] for z in (137,153)}
    output = {}
    for qid, plan in PLANS.items():
        q = source[qid]
        sheet = read(f'../../story/msq/quests/{qid}.json')
        lua = read(f'../../story/scenes/{qid}.json')
        doc = read(f'scenes/{qid}.json')
        require(q['questId']==sheet['id']==lua['questId']==doc['questId']==qid and q['level']==50,'identity')
        require(q['requirements']['previous']==[r['id'] for r in sheet['requirements']['previousQuests']]==
                [{65957:65956,65958:65957,65959:65956,65960:65959}[qid]],'prerequisite')
        for reward in (q['rewards'],sheet['rewards']):
            require(reward['gil']==[961,1343,1351,930][qid-65957] and not reward['items'] and
                    [(v['itemId'],v['count']) for v in reward['optionalItems']]==
                    ([(7060,2),(7059,2),(5825,1)] if qid==65960 else []),'reward')
        defs = {k:v.get('value') for k,v in lua['defines'].items()}
        scenes = {s['scene']:s['steps'] for s in lua['scenes']}
        roles = {s['scene']:s['role'] for i in doc['interactions'] for s in i['scenes']}
        roles.update({s['scene']:s['role'] for s in doc['unusedScenes']})
        todos = {t['completesSeq']:t for t in sheet['objectives']['todos']}
        require([s['seq'] for s in q['steps']]==list(range(len(plan)-1))+[255],'sequence')
        enemies, active, fades = [], [], []
        for st, last in zip(q['steps'],plan,strict=True):
            seq = st['seq']
            targets = todos[seq]['targets'] if seq else []
            st['targetEobj'] = [o for o in st['targetEobj'] if o['eobjId']!=2005121]
            if st['targetEobj']:
                obj, = st['targetEobj']
                actor, zone, row = obj['eobjId'], obj['territoryId'], obj['levelRow']
                ref, = [m for m in layouts[zone]['eobjs'] if m['instanceId']==row]
                require(ref['eobjBaseId']==actor and dist(ref['position'],obj['position'])<.01 and
                        [t['id'] for t in targets if t['kind']=='EObj' and t['role']=='target']==[actor],row)
                obj.update(layoutInstanceId=row,position=ref['position'],yaw=ref['yaw'],layer=ref['layer'])
                action = 41 if qid==65957 else 56
                require(defs['EVENT_ACTION_LOOKOUT_LONG' if action==41 else 'EVENT_ACTION_WATCHGUARD_MIDDLE']==action,'action')
                st.update(eventActionId=action,eventAction=actions[action],areaRows=[])
            else:
                npc, = st['targetEnpc']
                actor, zone, row = npc['enpcBaseId'], npc['territoryId'], npc['levelRow']
                ref, = [m for m in layouts[zone]['npcs'] if m['instanceId']==row]
                require(ref['enpcBaseId']==actor and dist(ref['position'],npc['position'])<.01 and
                        (not seq or [t['id'] for t in targets]==[actor]),row)
            if last is None:
                mobs = [t for t in targets if t['kind']=='BNpcBase' and t['role']=='enemy']
                require(st['type']=='kill' and len(mobs)==todos[seq]['qty'] and st['targetEobj'],seq)
                for mob, enemy in zip(mobs,st['kills'],strict=True):
                    key = mob['layoutInstanceId']
                    level, = [v for v in levels[zone] if v['levelRowId']==key]
                    require(key==defs[f'ENEMY{len(enemies)}'] and
                            level['bnpcBase']['value']==mob['id']==enemy['bnpcBaseId'] and
                            enemy['bnpcNameId']=={3660:3340,23:23,130:3342,24:24,305:236}[mob['id']],key)
                    event = enemy['eventEnemy']
                    event.update(levelRow=key,evidence='TC objective, ENEMY and Level row')
                    event['placement'].update(levelId=key,position=level['position'],yaw=level['yaw'],radius=level['radius'])
                    enemy.update(seq=seq,level=50,qty=1,qtySource='distinct placement',todoIndex=seq-1,counter=None)
                    enemies.append(enemy)
                st.update(type='station-proof',kills=[],interactions=[],scenes=[])
                continue
            rule, = [v for v in st['interactions'] if v['completesStep']]
            it, = [v for v in doc['interactions'] if v['sequence']==seq and v['completesStep']]
            require(it['actor']['id']==rule['actorId']==actor and it['playPlan']==rule['playPlan'],(qid,seq))
            if st['type']=='interact-eobj':
                require(it['headScene']==last-1 and [v['method'] for v in scenes[last-1]]==['return'] and
                        scenes[last][0]['method']=='PlayQuestGimmickReaction','reaction')
                extra, = [s for v in doc['interactions'] for s in v['scenes'] if s['scene']==last]
                it['scenes'].append(extra)
                for entry in (it,rule):
                    entry.update(confidence='e27-inferred',hasCutscene=extra['isCutscene'])
                    entry['playPlan'].append(dict(scene=last,playAfter=last-1,when=None))
                it['basis']=['Trial hypothesis: empty handler followed by target reaction.']
            require([s['scene'] for s in it['scenes']]==[s['scene'] for s in rule['playPlan']]==
                    ([0,1] if not seq else [last-1,last] if st['type']=='interact-eobj' else [last]),'scene plan')
            if seq==255:
                require({'QuestReward','QuestCompleted'}<={v['method'] for v in scenes[last]},'reward scene')
            for scene in it['scenes']:
                marks = [v['method'] for v in scenes[scene['scene']] if v['method'] in ('FadeIn','FadeOut')]
                if marks and marks[-1]=='FadeOut':
                    scene['fadeOutWithoutFadeIn']=True
                    it['needsFadeOrZoneMove']=True
                    fades.append(scene['scene'])
            it['placement']=rule['placement']=dict(territoryId=zone,levelRow=row)
            st.update(interactions=[rule],scenes=[{k:s[k] for k in ('scene','offer','accepted','reward','completed')} for s in it['scenes']])
            active.append(it)
        used = {s['scene'] for it in active for s in it['scenes']}
        doc.update(interactions=active,unusedScenes=[dict(scene=i,role=roles[i]) for i in sorted(scenes) if i not in used],
                   override='Offline fork trial. Watchpoints trigger via server only.')
        doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True,stepsWithOrderDpOnly=[])
        q.update(sceneMapFile=f'trial/scenes/{qid}.json',gates=[],capabilities=['eobj-interact'],sceneDispatch='inferred',
                 trial=dict(switch='OF_FORK65956',requires=f'OF_QUEST_TRIAL={qid}',eventEnemies=enemies,
                            source='TC objectives, layouts, scenes, definitions-e25d and e27-gap-data-2',
                            unverified=['Action binding, scene order, enemy names and levels, spawn timing.',f'Check fade exits {fades}.']))
        output[f'trial/{qid}.json']=q
        output[f'trial/scenes/{qid}.json']=doc
    return output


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
    print('PASS 65957-60. Scene and action bindings inferred. Live OPEN.')
