"""Regenerate only the opt-in 67116..67119 trial fixtures. Never enable them."""
import argparse
import json
from math import dist
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
QUESTS = ROOT / 'data/original-client/quests'
PLANS = {
    67116: [[0,1],[2],[5],[8],[12],[15,16]],
    67117: [[0,1,2],[7],[13],[19],[26]],
    67118: [[0,1],[7],[14],[19]],
    67119: [[0,1],[2],[4],[7],[8]],
}
# Stage, guard, Level, source, destination, territory listener row, area.
GATES = {
    67116: (3,1012309,5851901,155,418,6,5852700),
    67119: (2,1012331,5857233,418,397,2,5856599),
}
HQ = {67117: [10670,10712,10754,10838], 67118: [10796,10880,10922]}


def read(name):
    return json.loads((QUESTS / name).read_bytes())


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def build():
    verified = read('../../../work/codex/hw-base/arrival-routes/verified.json')
    previous = {p['Id']:p for p in verified['plans']}
    layouts = {z:read(f'../npcs/{z}.json')['npcs'] for z in (395,155,418,419,433,397)}
    output = {}
    for qid, plans in PLANS.items():
        q = read(f'e28-xdef-hw-1/{qid}.json')
        doc = read(f'e28-xdef-hw-1/scenes/{qid}.json')
        sheet = read(f'../../story/msq/quests/{qid}.json')
        lua = read(f'../../story/scenes/{qid}.json')
        require(qid == q['questId'] == doc['questId'] == sheet['id'] == lua['questId']
                and q['level'] == 50 and q['requirements']['previousJoin'] == 'all', qid)
        require(q['requirements']['previous'] == [v['id'] for v in sheet['requirements']['previousQuests']]
                == [65964 if qid == 67116 else qid-1], 'prior')
        reward = sheet['rewards']
        options = [(i,1,True) for i in HQ.get(qid,[])]
        if options:
            options.append((5825,5,False))
        require(reward['gil'] == (799 if qid == 67116 else 517) and reward['expFactor'] == 400
                and not reward['items'] and not reward['systemReward']
                and [(i['itemId'],i['count'],i['hq']) for i in reward['optionalItems']] == options,'reward')
        scenes = {s['scene']:s['steps'] for s in lua['scenes']}
        listeners = [(s['seq'],v['id']) for s in sheet['objectives']['sequences'] for v in s['listeners']]
        roles = {s['scene']:s['role'] for it in doc['interactions'] for s in it['scenes']}
        roles.update({s['scene']:s['role'] for s in doc['unusedScenes']})
        require([s['seq'] for s in q['steps']] == list(range(len(plans)-1))+[255], 'sequence')
        active = []
        for index,(st,plan) in enumerate(zip(q['steps'],plans,strict=True)):
            seq = st['seq']
            target, = st['targetEnpc']
            actor,zone,row = target['enpcBaseId'],target['territoryId'],target['levelRow']
            npc, = [v for v in layouts[zone] if v['instanceId'] == row]
            require(npc['enpcBaseId'] == actor and dist(npc['position'],target['position']) < .01, row)
            placement = dict(territoryId=zone,levelRow=row)
            if qid in GATES:
                old = previous[qid]['Steps'][index]
                require((old['Stage'],old['Scenes'],old['Actor']['Npc'],old['Actor']['Level'],old['Actor']['Area'])
                        == (seq,plan,actor,row,zone), 'route drift')
                stage,guard,level,src,dst,slot,area = GATES[qid]
                if seq == stage:
                    require(st['type'] == 'unknown' and (actor,row,zone) == (guard,level,src)
                            and q['steps'][index-1]['type']=='talk'
                            and q['steps'][index-1]['targetEnpc'][0]['levelRow']==level
                            and q['steps'][index+1]['targetEnpc'][0]['territoryId']==dst,'transfer endpoints')
                    require([(a['levelRow'],a['territoryId']) for a in st['areaRows']] == [(area,src)]
                            and [v['value'] for v in sheet['questParams'] if v['instruction']=='TERRITORYTYPE0']==[dst]
                            and lua['defines']['TERRITORYTYPE0']['value']==dst
                            and listeners[slot:slot+2]==[(seq,5020000),(seq,guard)], 'transfer listeners')
                    actor = 5020000
                    placement = dict(territoryId=dst)
                    st.update(type='instance-entry',arrivalTerritory=dst,targetEnpc=[],areaRows=[],
                              arrivalSource=dict(territoryId=src,levelRow=level,enpcBaseId=guard,
                                                 areaRow=area,listenerRow=slot))
            it, = [v for v in doc['interactions'] if v['sequence']==seq and v['actor']['id']==actor]
            rule, = [v for v in st['interactions'] if v['actorId']==actor]
            if seq:
                require(listeners[it['actor']['listenerRow']]==(seq,actor), (qid,seq,actor))
            require([v['scene'] for v in it['playPlan']] == [v['scene'] for v in rule['playPlan']]
                    == [v['scene'] for v in it['scenes']] == plan and set(plan)<=scenes.keys(), (qid,seq))
            if seq == 255:
                require({'QuestReward','QuestCompleted'} <= {v['method'] for i in plan for v in scenes[i]},'report')
            it['placement'] = rule['placement'] = placement
            st.update(interactions=[rule],scenes=[dict(scene=i,role=roles[i]) for i in plan])
            active.append(it)
        used = {i for p in plans for i in p}
        doc.update(interactions=active,unusedScenes=[dict(scene=i,role=roles[i]) for i in sorted(scenes) if i not in used],
                   override='Offline trial only. Native scene order and arrival timing OPEN.')
        doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True)
        q.update(sceneMapFile=f'trial/scenes/{qid}.json', gates=[], rewards=reward, sceneDispatch='inferred',
                 trial=dict(switch='OF_HW_GATEWAY',requires=f'OF_QUEST_TRIAL={qid}',
                            source='e28-xdef-hw-1, TC objectives, scenes, current NPC tables and arrival-routes',
                            unverified=['OPEN: live scene order, fade, transitions and reward choices.']))
        output[f'trial/{qid}.json'] = q
        output[f'trial/scenes/{qid}.json'] = doc
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--write',action='store_true')
    parser.add_argument('--check',action='store_true')
    args = parser.parse_args()
    for name,value in build().items():
        path = QUESTS/name
        blob = (json.dumps(value,ensure_ascii=False,indent=1)+'\n').encode()
        require(json.loads(blob)==value,'round trip '+name)
        if args.write:
            path.write_bytes(blob)
        if args.check:
            require(path.read_bytes()==blob, 'stale '+name)
    print('PASS 67116..67119 offline data, 20 steps, 2 territory listeners. Live OPEN.')
