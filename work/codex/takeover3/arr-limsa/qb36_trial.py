"""Build the isolated ManSea007 trial using local TC listeners and scene speakers."""
import argparse
import json
from pathlib import Path

root = Path(__file__).resolve().parents[4] / 'data/original-client/quests'


def read(path):
    return json.loads((root/path).read_bytes())


def build():
    q, = [x for x in read('definitions-e25d.json')['quests'] if x['questId']==66080]
    doc = read('scenes/66080.json')
    msq = read('../../story/msq/quests/66080.json')
    lua = read('../../story/scenes/66080.json')
    qb = read('../quest-battles/36.json')
    assert q['questId']==doc['questId']==lua['questId']==qb['quest']['id']==66080
    assert q['requirements']['previous']==[66225] and q['level']==14
    assert [s['seq'] for s in q['steps']]==[0,1,2,3,255]
    offer, trade, prompt, battle, report = q['steps']
    assert [(n['enpcBaseId'],n['territoryId'],n['levelRow']) for s in q['steps'] for n in s['targetEnpc']]==[
        (1000972,128,1673081), (1003282,128,4102426), (1003283,138,4102420), (1003282,128,4102426)]
    listeners = {s['seq']:s['listeners'] for s in msq['objectives']['sequences']}
    assert [[(a['id'],a['role']) for a in listeners[k] if a['todoIndex']!=255] for k in (1,2,3,255)]==[
        [(1003282,'target')],[(1003283,'target')],[(5020000,'content-result')],[(1003282,'target')]]
    assert battle['type']=='quest-battle' and battle['questBattleId']==qb['questBattleId']==36
    duty, = qb['dutyListenerRows']
    assert duty['listener']==5020000 and duty['sequence']==3 and qb['resultSequence']==3
    assert 'weak:battle-prompt-by-proximity' in qb['entry']['basis']
    variables, = [v for v in read('quest-vars.json')['quests'] if v['questId']==66080]
    vv = {s['seq']:s for s in variables['seqs']}
    item, = vv[1]['items']
    target, = vv[2]['targets']
    assert (item['eventItemId'],item['var'],item['seed'])==(2000519,'UI8BH',1)
    assert (target['id'],target['var'],target['threshold'])==(1003283,'UI8AL',1)
    decoded = {s['scene']:s['steps'] for s in lua['scenes']}
    assert [(n,s['args']) for n,ss in decoded.items() for s in ss if s['method']=='YesNoQuestBattle']==[
        (4,[{'define':'QUESTBATTLE0'}])]
    assert any('SEQ_2' in x.get('condition','') and 'p3 == ACTOR2 and 1 <= p1:GetQuestUI8AL' in x['condition']
               and x['args']==[False] for x in lua['hooks']['IsAcceptEvent']['steps'])
    assert any(x['method']=='NpcTrade' for x in decoded[2])
    assert any(x['method']=='QuestReward' for x in decoded[12])
    assert [x['args'] for x in decoded[10] if x['method']=='PlayCutScene']==[[{'define':'CUT_SCENE_03'}]]
    rows = {r['headScene']:r for r in doc['interactions']}
    scenes = {s['scene']:s for r in rows.values() for s in r['scenes']}
    # The auto-alignment attached the prompt to a trade in another territory.
    # The speaker changes from REYNER to RYSSFLOH exactly at the sole QB prompt.
    assert scenes[4]['speakers']==['RYSSFLOH'] and scenes[4]['startsQuestBattle']['questBattleId']==36
    assert scenes[11]['speakers']==['REYNER'] and scenes[11]['role']=='talk'
    assert rows[2]['tradeItems'][0]['eventItemId']==2000519
    assert [p['scene'] for p in rows[2]['playPlan']]==[2,3,4]
    assert rows[2]['playPlan'][1]['when']['value']==1 and rows[2]['playPlan'][1]['when']['op']=='=='
    assert rows[5]['actor']['define']=='ACTOR2'
    prompt['targetEobj'] = []
    prompt['interactions'] = [a for a in prompt['interactions'] if a['actorId']==1003283]
    prompt['todos'][0]['qty'] = 1
    kept = []
    for step, original, numbers in [(offer,0,[0,1]),(trade,2,[2,3]),(prompt,5,[4]),(report,12,[11,12])]:
        row = rows[original]
        i, = step['interactions']
        assert row['sequence']==step['seq'] and row['actor']['id']==i['actorId']==step['targetEnpc'][0]['enpcBaseId']
        ss = [scenes[n] for n in numbers]
        plan = row['playPlan'][:len(ss)]
        if original in (5,12):
            plan = [dict(scene=numbers[0],playAfter=None,when=None)]
            if original==12:
                plan.append(dict(scene=12,playAfter=11,when=dict(returnIndex=None,op='any',value=None,
                            meaning='After the report dialogue returns (INFERRED)')))
        row.update(scenes=ss,needsFadeOrZoneMove=any(s['fadeOutWithoutFadeIn'] for s in ss),
                   basis=['TC listener and decoded speakers. Alignment INFERRED.'])
        row.pop('alignCost',None)
        for obj in (row,i):
            obj.update(headScene=numbers[0],playPlan=plan,confidence='order-exact',completesStep=True,
                       hasCutscene=any(s['isCutscene'] for s in ss),
                       startsQuestBattle=scenes[4]['startsQuestBattle'] if original==5 else None)
        step['scenes'] = [{k:s[k] for k in ('scene','offer','accepted','reward','completed')} for s in ss]
        kept.append(row)
    doc['interactions'] = kept
    doc['unusedScenes'].extend(dict(scene=n,role=scenes[n]['role']) for n in (5,6,7,10))
    doc['readiness'] = dict(stepsWithoutMapping=[],stepsWithOrderDpOnly=[],mappedForPlay=False,mappedButUnconfirmed=True)
    doc['override'] = dict(trial=True,source='ManSea007 TC listeners, scene 4 RYSSFLOH and scene 11 REYNER')
    q.pop('gates')
    q.update(sceneMapFile='trial/scenes/66080.json',
             trial=dict(order='INFERRED',source='ManSea007_00544, TC objective listeners and scene speakers',
                        unverified=['trade and report transitions','post-battle cutscene 10 timing',
                                    'ambient dialogue 5-7','QB36 combat and nameplates']))
    return [('trial/66080.json',q),('trial/scenes/66080.json',doc)]


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    check = parser.parse_args().check
    for name,obj in build():
        path = root/name
        text = json.dumps(obj,ensure_ascii=False,indent=1)+'\n'
        if check:
            if path.read_text(encoding='utf-8')!=text:
                raise ValueError('Stale trial '+name)
        else:
            path.write_bytes(text.encode())
    print('PASS 66080 trade 2/3, prompt 4 at 4102420, QB36, report 11/12')
