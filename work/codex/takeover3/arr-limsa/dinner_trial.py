"""Rebuild the isolated ManSea009 dinner trial from TC listeners, items and speakers."""
import argparse
from copy import deepcopy
import json
from pathlib import Path

root = Path(__file__).resolve().parents[4] / 'data/original-client/quests'


def read(path):
    return json.loads((root/path).read_bytes())


def build():
    q, = [x for x in read('definitions-e25d.json')['quests'] if x['questId']==66081]
    doc = read('scenes/66081.json')
    msq = read('../../story/msq/quests/66081.json')
    lua = read('../../story/scenes/66081.json')
    assert q['questId']==doc['questId']==lua['questId']==msq['id']==66081
    assert q['requirements']['previous']==[66226] and q['rewards']['gil']==319
    assert [s['seq'] for s in q['steps']]==[0,1,255]
    offer, door, reward = q['steps']
    assert [(n['enpcBaseId'],n['territoryId'],n['levelRow']) for s in q['steps'] for n in s['targetEnpc']]==[
        (1000972,128,1673081), (1001029,129,4054953), (1002694,198,4087076)]
    listeners = {s['seq']:s['listeners'] for s in msq['objectives']['sequences']}
    assert [[(a['id'],a['role']) for a in listeners[k]] for k in (1,255)]==[
        [(1001029,'target'),(1003355,'present')],[(1002694,'target'),(1001029,'present-indexed')]]
    maker, = [x for x in msq['scriptActors'] if x['id']==1003355]
    assert [(x['territoryId'],x['levelId']) for x in maker['placementCandidates']]==[(129,4146187)]
    # The decompiled GetNumOfItems expression is ambiguous. The explicit item,
    # slot, prerequisite reward and two distinct dialogues agree on wearing it.
    prev, = [x for x in read('playable.json')['quests'] if x['questId']==66226]
    gift, = prev['rewards']['items']
    assert (gift['itemId'],gift['count'])==(3760,1)
    items = read('../items/items.json')
    boots, = [x for x in items['rows'] if x['id']==3760]
    assert boots['slots']==[7] and items['slotIndexNames'][7]=='Feet' and boots['unique']
    defs = lua['defines']
    assert [defs[k]['value'] for k in ('RITEM0','TERRITORYTYPE0','POPRANGE0','POPRANGE1')]==[3760,198,4146938,4146949]
    assert any('SEQ_1' in x.get('condition','') and 'ACTOR1' in x['condition'] and
               'RITEM0' in x['condition'] and 'QUALIFICATION_EQUIP' in str(x['args'])
               for x in lua['hooks']['IsQualified']['steps'])
    assert any('SEQ_1' in x.get('condition','') and 'p3 == ACTOR1 and 1 <= p1:GetQuestUI8AL' in x['condition']
               and x['args']==[False] for x in lua['hooks']['IsAcceptEvent']['steps'])
    decoded = {s['scene']:s['steps'] for s in lua['scenes']}
    for n,suffixes in [(2,[10]),(3,[13]),(5,[11,12]),(8,[40,41])]:
        assert [s['textKey'] for s in decoded[n] if s['kind']=='talk']==[
            'TEXT_MANSEA009_00545_ZANTHAEL_000_'+str(i) for i in suffixes]
    assert any(s['method']=='YesNo' and s['args'][-1]=={'define':'DEFAULT_NO'} for s in decoded[8])
    assert [(s['method'],s['args']) for n in (2,3,4,5,6) for s in decoded[n] if s['kind']=='return']==[('return',[])]*5
    assert any(s['method']=='QuestReward' for s in decoded[7])
    cuts = [dict(define=s['args'][0]['define'],id=s['cutsceneIds'][0]) for s in decoded[4] if s['method']=='PlayCutScene']
    assert [s['id'] for s in cuts]==[137,63,223]
    rows = {r['headScene']:r for r in doc['interactions']}
    assert [(r['actor']['id'],r['completesStep']) for r in (rows[6],rows[7],rows[8])]==[
        (1003355,False),(1002694,True),(1001029,False)]
    wrong, = rows[5]['scenes']
    assert wrong['speakers']==['ZANTHAEL'] and wrong['talkLines']==2
    def scene(n):
        return dict(wrong,scene=n,role='cutscene' if n==4 else 'talk',
                    speakers=[] if n==4 else ['ZANTHAEL'],talkLines=0 if n==4 else 1,
                    isCutscene=n==4,cutscenes=cuts if n==4 else [],fadeOutWithoutFadeIn=n==4,hasFade=n==4)
    def branch(ok):
        ss = [scene(2),scene(3),scene(4)] if ok else [scene(2),wrong]
        plan = [dict(scene=2,playAfter=None,when=None)]
        for a,b in zip(ss,ss[1:]):
            plan.append(dict(scene=b['scene'],playAfter=a['scene'],when=dict(
                returnIndex=None,op='any',value=None,meaning='After dialogue returns (INFERRED)')))
        row = deepcopy(rows[5])
        row.pop('alignCost',None)
        row.update(headScene=2,scenes=ss,playPlan=plan,confidence='order-exact',
                   hasCutscene=ok,needsFadeOrZoneMove=ok,completesStep=ok,nextSequenceOnComplete=255 if ok else None,
                   basis=['INFERRED: scene 3 acknowledges the boots; scene 5 asks the player to put them on.'],
                   trialEquipped=ok)
        return row
    yes,no = branch(True),branch(False)
    doc['interactions'] = [rows[0],yes,no,rows[6],rows[7],rows[8]]
    doc['unusedScenes'] = [x for x in doc['unusedScenes'] if x['scene']==1]
    doc['readiness'] = dict(stepsWithoutMapping=[],stepsWithOrderDpOnly=[],mappedForPlay=False,mappedButUnconfirmed=True)
    doc['override'] = dict(trial=True,source='ManSea009 TC speakers and RITEM0, branches INFERRED')
    for st,primary in [(offer,rows[0]),(door,yes),(reward,rows[7])]:
        st['scenes'] = [{k:s[k] for k in ('scene','offer','accepted','reward','completed')} for s in primary['scenes']]
    first,helper = door['interactions']
    assert first['actorId']==1001029 and helper['actorId']==1003355
    first.update({k:yes[k] for k in ('headScene','confidence','playPlan','hasCutscene','completesStep')})
    helper['confidence'] = rows[6]['confidence'] = 'order-exact'
    q.pop('gates')
    q.update(sceneMapFile='trial/scenes/66081.json',capabilities=['cutscene','scene-zone-move'],
             trial=dict(order='INFERRED',source='ManSea009_00545, TC objective listeners, RITEM0 and scene speakers',
                        equipItem=3760,unverified=['dialogue branch timing','cutscene transitions and arrival',
                                                  'replacement cost','scene 8 choice result']))
    return [('trial/66081.json',q),('trial/scenes/66081.json',doc)]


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
    print('PASS 66081 boots 3760, scenes 2/3/4 vs 2/5, entry 8, report 7')
