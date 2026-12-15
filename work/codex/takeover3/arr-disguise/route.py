"""Build the isolated 66110 trial. Branch order is inferred, not a live capture."""
import argparse
import json
from pathlib import Path

QUESTS = Path(__file__).resolve().parents[4] / 'data/original-client/quests'
# seq, NPC, Level/layout, head, speaker, first talk text number
ROUTE = [
    (0, 1003929, 3967311, 0, 'ISEMBARD', 1),
    (1, 1003947, 3994670, 2, 'KNERL', 10),
    (1, 1004325, 4102245, 5, 'SWAENHYLT', 15),
    (1, 1004327, 4102248, 8, 'AURILDIS', 20),
    (1, 1004506, 4091628, 11, 'ERMEGARDE', 25),
    (1, 1004556, 4092796, 14, 'ADELSTAN', 30),
    (2, 1004324, 4102241, 19, 'THANCRED', 50),
    (3, 1004330, 4102255, 20, 'THANCRED', 60),
    (255, 1005116, 4170055, 24, 'MINFILLIA', 60),
]
# The branch with the poverty dialogue advances. The other branch is dialogue only.
BRANCHES = {2:(11,12), 5:(16,18), 8:(21,23), 11:(26,28), 14:(31,32), 20:(70,65)}


def require(ok, label):
    if not ok:
        raise ValueError('66110: '+label)


def read(rel):
    return json.loads((QUESTS / rel).read_bytes())


def plan(*numbers):
    return [dict(scene=n, playAfter=numbers[i-1] if i else None, when=None)
            for i,n in enumerate(numbers)]


def describe(n, steps, speaker, text):
    methods = [s['method'] for s in steps]
    talks = [s for s in steps if s['method']=='Talk']
    require(talks[0]['speakerKey']==speaker and int(talks[0]['textKey'].split('_')[-1])==text,
            'speaker or text '+str(n))
    require([s['args'] for s in steps if s['method']=='return']==[[]] and
            not set(methods).intersection(('NpcTrade','QuestOffer','QuestReward','QuestCompleted','CutScene')),
            'expected dialogue '+str(n))
    require(('FadeIn' in methods)==('FadeOut' in methods)==(n==21), 'fade '+str(n))
    return dict(scene=n, role='talk', returns=[dict(cond=None,args='[]')], isCutscene=False,
                cutscenes=[], fadeOutWithoutFadeIn=False, hasFade='FadeIn' in methods,
                handsOverItems=False, startsQuestBattle=None, speakers=sorted({s['speakerKey'] for s in talks}),
                talkLines=len(talks), offer=False, accepted=False, reward=False, completed=False, empty=False)


def build():
    q, = [x for x in read('definitions-e25d.json')['quests'] if x['questId']==66110]
    doc = read('scenes/66110.json')
    sheet = read('../../story/msq/quests/66110.json')
    script = read('../../story/scenes/66110.json')
    defs = script['defines']
    scenes = {s['scene']:s['steps'] for s in script['scenes']}
    require(sheet['id']==script['questId']==doc['questId']==66110 and
            q['nativeId']==sheet['nativeId']==script['nativeId']==doc['nativeId']=='SubWil129_00574' and
            q['requirements']['previous']==[66158] and q['level']==19, 'identity')
    require([defs[f'RITEM{i}']['value'] for i in (0,1)]==[2995,3306], 'outfit')
    vars_row, = [x for x in read('quest-vars.json')['quests'] if x['questId']==66110]
    shared, = [x for x in vars_row['seqs'] if x['seq']==1]
    require(shared['kind']=='shared' and [(x['id'],x['var'],x['threshold']) for x in shared['targets']]
            ==[(r[1],'UI8AL',5) for r in ROUTE if r[0]==1], 'shared counter')
    layout = {(area,n['instanceId']):n for area in (145,212) for n in read(f'../npcs/{area}.json')['npcs']}
    steps = {s['seq']:s for s in q['steps']}
    require(list(steps)==doc['sequences']==[0,1,2,3,255], 'sequence')
    for seq,step in steps.items():
        ids = [(r[1],r[2]) for r in ROUTE if r[0]==seq]
        require([(t['enpcBaseId'],t['levelRow']) for t in step['targetEnpc']]==ids, 'targets')
        if seq:
            todo, = [t for t in sheet['objectives']['todos'] if t['completesSeq']==seq]
            require([v['levelId'] for v in todo['levelDetails']]==[site for _,site in ids], 'objective')
        step['interactions'] = [r for r in step['interactions'] if r['completesStep']]
        require([r['actorId'] for r in step['interactions']]==[a for a,_ in ids], 'interactions')
    doc['interactions'] = [it for it in doc['interactions'] if it['completesStep']]
    require(len(doc['interactions'])==len(ROUTE), 'progress count')
    for seq,npc,site,head,speaker,text in ROUTE:
        step = steps[seq]
        area = 212 if seq==255 else 145
        ref, = [x for x in step['targetEnpc'] if x['enpcBaseId']==npc]
        node = layout[area,site]
        require(ref['territoryId']==area and node['enpcBaseId']==npc and
                all(abs(a-b)<.001 for a,b in zip(node['position'],ref['position'],strict=True)), 'placement')
        it, = [x for x in doc['interactions'] if x['sequence']==seq and x['actor']['id']==npc]
        rule, = [x for x in step['interactions'] if x['actorId']==npc]
        require(defs[it['actor']['define']]['value']==npc and it['playPlan']==rule['playPlan'], 'actor or plan')
        it['placement'] = rule['placement'] = dict(territoryId=area,levelRow=site)
        if seq in (0,255):
            expected = [0,1] if seq==0 else [24]
            require([p['scene'] for p in it['playPlan']]==expected and
                    [s['scene'] for s in it['scenes']]==expected, 'offer or report')
            continue
        parts = [describe(head,scenes[head],speaker,text)]
        if head in BRANCHES:
            require(doc['sapphireReferenceChain'][str(head)]==[head+1,head+2], 'reference branches')
            yes,no = BRANCHES[head]
            parts.append(describe(head+1,scenes[head+1],speaker,yes))
            it['undressedScenes'] = [parts[0],describe(head+2,scenes[head+2],speaker,no)]
            it['undressedPlan'] = rule['undressedPlan'] = plan(head,head+2)
        it.update(scenes=parts, basis=['TC speaker and dialogue keys','inferred order and equipment branch'],
                  alignCost=None, label='Trial only, branch and playback order not live-confirmed')
        for target in (it,rule):
            target.update(headScene=head, playPlan=plan(*(s['scene'] for s in parts)),
                          confidence='inferred-speaker')
    require(any(s['method']=='QuestAccepted' for s in scenes[1]) and
            any(s['method']=='QuestReward' for s in scenes[24]), 'accept and reward')
    doc.update(unusedScenes=[dict(scene=n,role='unverified listener') for n in (17,18,23)],
               alignCost=None, override='66110 trial, static speaker and outfit inference')
    doc['readiness']['stepsWithOrderDpOnly'] = []
    q.update(sceneMapFile='trial/scenes/66110.json', gates=['Unverified disguise scene chains and fade recovery'],
             trial=dict(switch='OF_QUEST_TRIAL', source='TC objectives, NPC layouts, scene keys and reference chains',
                        unverified=['dialogue order and equipment branches','scene 21 fade recovery',
                                    'reminder 17 and replacement clothes 18/23 excluded']))
    return [('trial/66110.json',q),('trial/scenes/66110.json',doc)]


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    check = parser.parse_args().check
    for name,obj in build():
        path = QUESTS/name
        text = json.dumps(obj,ensure_ascii=False,indent=1)+'\n'
        if check:
            require(path.read_text(encoding='utf-8')==text,'stale '+name)
        else:
            path.write_bytes(text.encode())
    print('PASS 66110: nine placements, five UI8AL speakers, six inferred outfit branches, report 24')
