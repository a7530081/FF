"""66726 held trial. Build in memory only. No inferred escort or duty auto-clear."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4] / 'data/original-client/quests'


def read(name):
    return json.loads((ROOT / name).read_bytes())


def expect(ok, what):
    if not ok:
        raise ValueError('66726: ' + what)


def build():
    q = read('e27-gap-data-1/66726.json')
    doc = read('scenes/66726.json')
    lua = read('../../story/scenes/66726.json')
    sheet = read('../../story/msq/quests/66726.json')
    playable = {v['questId']: v for v in read('playable.json')['quests']}
    expect(q['questId'] == doc['questId'] == lua['questId'] == sheet['id'] == 66726, 'identity')
    for before, after in zip((69410,69411,69412,69413,66725,66726), (69411,69412,69413,66725,66726,66727)):
        expect((q if after == 66726 else playable[after])['requirements']['previous'] == [before], 'chain')
    expect(q['rewards']['gil'] == sheet['rewards']['gil'] == 2842 and
           not q['rewards']['items'] and not q['rewards']['optionalItems'], 'report')
    steps = {st['seq']: st for st in q['steps']}
    expect(list(steps) == doc['sequences'] == [0,1,2,3,4,5,6,7,8,255], 'sequence')
    expect([v['levels'] for v in sheet['objectives']['todos']] ==
           [[4491746],[4516239],[4491855],[4550125,4491855],[4491865],[4516242],[4536271],[4516240],[4307834]], 'locations')
    defs = {k:v.get('value') for k,v in lua['defines'].items()}
    scenes = {v['scene']: v['steps'] for v in lua['scenes']}
    for i,method in [(0,'QuestOffer'),(1,'QuestAccepted'),(2,'WalkOut'),(3,'Dismount'),
                     (8,'PrepareMovableEvent'),(17,'PrepareMovableEvent'),(20,'Talk'),
                     (24,'PlayQuestGimmickReaction'),(32,'PlayCamera'),(35,'QuestReward'),(35,'QuestCompleted')]:
        expect(any(p['method'] == method for p in scenes[i]), f'scene {i}')
    expect(any(p['method']=='ScreenImage' and p['args']==[{'define':'UNLOCK_DUNGEON_MOOGLE_HARD'}]
               for p in scenes[25]), 'unlock display')
    duty, = sheet['content']['instanceContent']
    expect((defs['INSTANCEDUNGEON0'],duty['instanceContentId'],duty['cfcId'],duty['territoryId']) ==
           (20011,20011,66,1067) and q['instances'][0]['cfcId']==66, 'trial')
    layout = read('../npcs/152.json')
    npcs = {}
    for actor, instance in [(1008279,4496468),(1008276,4491855),(1008277,4491865)]:
        row, = [r for r in layout['npcs'] if r['instanceId']==instance and r['enpcBaseId']==actor]
        npcs[actor] = dict(enpcBaseId=actor, levelRow=instance, position=row['position'], name=row['name'],
                           territoryId=152, evidence='client-layout')
    objects = {}
    for i,(actor,instance) in enumerate([(2003347,4550125),(2003057,4517325),(2003046,4516242)]):
        row, = [r for r in layout['eobjs'] if r['instanceId']==instance and r['eobjBaseId']==actor]
        expect(row['layer']=='QST_GaiUse116' and defs[f'EOBJECT{i}']==actor, 'object')
        objects[actor] = dict(eobjId=actor, levelRow=instance, layoutInstanceId=instance, name=row['name'],
                              territoryId=152, evidence='client-layout',
                              **{k:row[k] for k in ('position','yaw','layer')})
    ranges = [4500856,4500863,4500869,4500872,4500873,4500875,4500877]
    rings = {v['levelRow']:v for v in read('range-triggers.json')['rows'] if v['questId']==66726}
    expect(set(rings)==set(ranges), 'range count')
    for i,r in enumerate(ranges):
        v = rings[r]
        expect(defs[f'EVENTRANGE{i}']==r and v['territory']==152 and
               (v['seq'],v['serverEffect'])==((4,'none') if i else (2,'set-counter')), 'range effect')
    hooks = lua['hooks']['IsAcceptEvent']['steps']
    for seq,key in ((2,'EVENTRANGE0'),(4,'EOBJECT0')):
        expect(any(v['args']==[False] and f'== SEQ_{seq} and' in v.get('condition','') and
                   f'== {key} and 1 <= p1:GetQuestUI8AL' in v['condition'] for v in hooks), 'repeat gate')
    ids = [defs[f'ENEMY{i}'] for i in range(14)]
    expect(ids == [4515258,4515416,4515569,4515570,4515571,4515572,4515578,4515579,
                   4515587,4515588,4515586,4515582,4515580,4515581], 'layout ids')
    expect({e['layoutInstanceId'] for e in sheet['enemies']}==set(ids), 'sheet enemy list')
    for seq in (3,4):
        expect(any(v['args']==[{'define':'BNPCNAME0'}] and
                   f'== SEQ_{seq} and p2:GetLayoutId() == ENEMY0' in v.get('condition','')
                   for v in lua['hooks']['GetBattleNpcNameId']['steps']), 'escort name override')
    rows = {}
    for g in read('../spawns/152.json')['separate']['legacyQuest']:
        if g['layer']!='QST_GaiUse116':
            continue
        for point in g['points']:
            key = point['instanceId']
            if key in ids:
                expect(key not in rows,'duplicate placement')
                rows[key] = dict(levelRow=key, territoryId=152, position=point['position'], level=point['level'],
                                 bnpcBaseId=g['bnpcBase']['value'], candidateNameId=g['bnpcName']['id']['value'])
    expect([rows[i]['bnpcBaseId'] for i in ids]==[2482,47,2483,2483,2483,2484,2485,2485,2487,2487,2488,2486,2485,2485], 'bases')
    escort = rows[ids[0]]
    expect(escort['candidateNameId']==2359 and defs['BNPCNAME0']==2358, 'name conflict')
    escort.update(bnpcNameId=2358, evidence='GetBattleNpcNameId, seq 3/4. Protected role inferred.')
    # Listener order suggests groups but cannot establish actual spawn timing.
    order = [v['condition'].split(' == ')[-1] for v in hooks if v['args']==[True] and
             '== SEQ_4 and' in v.get('condition','') and v['condition'].split(' == ')[-1].startswith(('EVENTRANGE','ENEMY'))]
    groups = [[1],[2,3,4],[5],[6,7],[8,9,10],[11,12,13]]
    expect(order == [key for i,a in enumerate(groups,1) for key in [f'EVENTRANGE{i}',*[f'ENEMY{j}' for j in a]]] + ['ENEMY0'], 'listener order')
    candidate = [dict(trigger=ranges[i], placements=[rows[ids[j]] for j in a]) for i,a in enumerate(groups,1)]
    # Retain original alignment only as evidence, never drive a host from order-dp alone.
    for seq in range(2,9):
        st = steps[seq]
        st.update(type='station-proof',kills=[],interactions=[],scenes=[],targetEobj=[])
    steps[2]['targetEnpc']=[npcs[1008279]]
    steps[4]['targetEobj']=[objects[2003347]]
    steps[6]['targetEobj']=[objects[2003046]]
    steps[255]['interactions']=[v for v in steps[255]['interactions'] if v['headScene']==35]
    steps[255]['targetEnpc']=steps[255]['targetEnpc'][:1]
    steps[255]['targetEobj']=[]
    doc['interactions']=[v for v in doc['interactions'] if v['headScene'] in (0,2,35)]
    expect(sorted(v['headScene'] for v in doc['interactions'])==[0,2,35],'anchors')
    doc['readiness'].update(mappedForPlay=False, mappedButUnconfirmed=True)
    doc['override']='Held offline. No automatic scene dispatch for steps 2 through 8.'
    q.update(sceneMapFile='trial/scenes/66726.json', sceneDispatch='inferred',
             trial=dict(registrable=False, escort=escort, candidateGroups=candidate,
                        optionalObject=objects[2003057], candidateScenes={'2':[3],'3':[8],'4':[17],'5':[20],
                        '6':[24,25],'7':[],'8':[32]}, dutyClearCandidate=dict(seq=7,cfcId=66,returnSeq=8),
                        unverified=['OPEN seq 2 range versus actor, escort start/retry 8/17, protection and path.',
                                    'OPEN range to enemy timing, names and completion. No kill credit from presence.',
                                    'OPEN seq 5 scene 20, seq 6 reaction and unlock, seq 8 return scene 32.',
                                    'OPEN CFC 66 encounter and verified clear. No host adapter.']))
    expect(not q['e27']['registrable'] and q['gates'] and all(not st['kills'] for st in steps.values()), 'held')
    return {'trial/66726.json':q,'trial/scenes/66726.json':doc}


if __name__=='__main__':
    for path, data in build().items():
        expect(json.loads(json.dumps(data,allow_nan=False))==data, path)
    print('PASS 66726 in memory. 7 ranges, 1 escort, 13 placements, CFC 66. OPEN host/dispatch/clear.')
