"""Rebuild the offline fixture and the separately gated 66087 trial."""
import argparse
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
DATA = ROOT / 'data'
QUESTS = DATA / 'original-client/quests'


def require(ok, label):
    if not ok:
        raise ValueError('66087: '+label)


def read(path):
    return json.loads(path.read_bytes())


def build():
    sheet = read(DATA / 'story/msq/quests/66087.json')
    script = read(DATA / 'story/scenes/66087.json')
    lane = read(QUESTS / 'e27-gap-cap-3/66087.json')
    source = read(QUESTS / 'scenes/66087.json')
    quest = lane['definition']
    require(sheet['id']==quest['questId']==66087 and quest['requirements']['previous']==[66164], 'identity')
    require([(s['seq'],s['type']) for s in quest['steps']]==[
        (0,'accept'),(1,'deliver-item'),(2,'wait-at-location'),(3,'quest-battle'),(255,'report')], 'step order')
    require(quest['steps'][3]['questBattleId']==38, 'battle id')
    actors = {a['id']:a['placementCandidates'] for a in sheet['scriptActors']}
    points = {1001353:(130,3146810),1004005:(131,4094111),1004002:(210,4094165),1004003:(210,4094167)}
    for n,(actor,point) in enumerate(points.items()):
        require(script['defines']['ACTOR'+str(n)]['value']==actor and
                [(p['territoryId'],p['levelId']) for p in actors[actor]]==[point], 'ACTOR'+str(n))
    require([(t['completesSeq'],t['levelDetails'][0]['levelId'],t['targets'][0]['id'])
             for t in sheet['objectives']['todos']]==[
                 (1,4094165,1004002),(2,3978247,2001427),(3,10113469,5020000),(255,4094167,1004003)], 'targets')
    expected = [(0,1001353,[0,1,2]),(1,1004005,[3]),(1,1004002,[4,5]),(2,2001427,[8]),
                (2,1004002,[9]),(255,1004005,[11]),(255,1004003,[12,13]),(255,1004002,[14])]
    require([(x['actorSpawnSeq'],x['listener']) for x in lane['listenersRaw']]==
            [(1,1004005),(1,1004002),(2,2001427),(2,1004002),(3,5020000),(255,1004005),(255,1004003),(255,1004002)],
            'listener order')
    scenes = {x['scene']:x['steps'] for x in script['scenes']}
    for n in (3,11):
        require(any(x.get('speakerKey')=='SULTANSWORMA' for x in scenes[n]) and
                any(x['method']=='YesNo' for x in scenes[n]), 'guard '+str(n))
    trade = script['hooks']['GetNpcTradeItemInfo']['steps'][0]
    require(sheet['itemsUsed'][0]['eventItemId']==script['defines']['ITEM0']['value']==2000398 and
            'p2 == SEQ_1 and p3 == ACTOR2' in trade['condition'] and
            '1=ITEM0, 2=1,' in trade['args'][0]['expr'] and
            any(x.get('speakerKey')=='OWYNE' for x in scenes[5]), 'letter and briefing')
    require(scenes[8][0]['args']==[{'define':'QUESTBATTLE0'}] and
            any(x['method']=='QuestReward' for x in scenes[12]) and
            any(x['method']=='QuestCompleted' for x in scenes[13]), 'prompt and report')
    candidate = runpy.run_path(str(ROOT / 'work/original-client-run/qb38_candidate.py'))['candidate']
    doc = candidate(source,script,lane)
    require([(it['sequence'],it['actor']['id'],[s['scene'] for s in it['scenes']]) for it in doc['interactions']]
            ==expected, 'scene joins')
    steps = {(s['seq'],i['actorId']):i for s in quest['steps'] for i in s['interactions']}
    require(list(steps)==[(seq,actor) for seq,actor,_ in expected], 'step joins')
    for it in doc['interactions']:
        seq,actor = it['sequence'],it['actor']['id']
        it['placement'] = dict(zip(('territoryId','levelRow'),points.get(actor,(141,3978247))))
        require([p['scene'] for p in it['playPlan']]==[sc['scene'] for sc in it['scenes']], 'plan')
        if (seq,actor)==(1,1004002):
            letter, = it['tradeItems']
            require(letter['eventItemId']==2000398 and it['playPlan'][1]['playAfter']==4 and
                    it['playPlan'][1]['when']['value']==1, 'confirmed letter')
            letter['count'] = 1
        require(bool(it.get('startsQuestBattle'))==((seq,actor)==(2,2001427)), 'only designated site can prompt')
        require(it['completesStep']==((seq,actor) in {(0,1001353),(1,1004002),(255,1004003)}), 'credit')
        rule = steps[seq,actor]
        for key in ('headScene','playPlan','hasCutscene','handsOverItems','tradeItems','startsQuestBattle',
                    'completesStep','confidence','placement'):
            rule[key] = it[key]
    after = doc['pendingAfterWin']
    require((after['scene']['scene'],after['sequence'],after['status'])==(10,3,'OPEN')
            and not quest['steps'][3]['interactions'], 'cutscene 196 stays unbound')
    doc['override'] = dict(offlineOnly=True,source='work/original-client-run/qb38_candidate.py',
                           open=['guard room transfer','battle victory timing','scene 10 playback carrier'])
    quest.update(enabled=False,registered=False,live=False,sceneMapFile='shadow-scenes.json',
                 sceneDispatch='incomplete',pendingAfterWin=dict(scene=10,sequence=3,cutscene=196,status='OPEN'))
    import copy
    trial = copy.deepcopy(quest)
    for k in ('enabled','registered','live'):
        del trial[k]
    trial.update(sceneMapFile='trial/scenes/66087.json',trial=dict(order='INFERRED',
        unverified=['guard reply','battle timing and helper targeting','post-win scene 10']))
    obj, = trial['steps'][2]['targetEobj']
    marker, = [x for x in read(DATA/'original-client/npcs/141.json')['eobjs'] if x['instanceId']==3978247]
    require(marker['eobjBaseId']==obj['eobjId']==2001427 and obj['levelRow']==3978247 and
            marker['questUses']==[dict(questId=66087,seq=2,role='target')] and
            all(abs(a-b)<.001 for a,b in zip(marker['position'],obj['position'],strict=True)), 'site')
    obj['yaw']=marker['yaw']
    mapped=copy.deepcopy(doc)
    mapped['override'].update(offlineOnly=False,trialOnly=True)
    return {'shadow-quest.json':quest,'shadow-scenes.json':doc,
            QUESTS/'trial/66087.json':trial,QUESTS/'trial/scenes/66087.json':mapped}


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    check = parser.parse_args().check
    for name,value in build().items():
        path = HERE / name
        text = json.dumps(value, ensure_ascii=False, indent=1)+'\n'
        if check:
            require(path.read_text(encoding='utf-8')==text, 'stale '+str(name))
        else:
            path.write_bytes(text.encode())
    print('PASS offline 66087: 4/5 letter, 8 site, 9 reminder, 10 OPEN, 12/13 report, 3/11 guard')
