"""Rebuild only the opt-in 65879 overlay. Scene 8 at the wait site is inferred."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
QUESTS = ROOT / 'data/original-client/quests'
sys.path.insert(0, str(ROOT/'work/original-client-run/sheets'))
from _s import rd

# Sequence -> territory, base, layout instance, scene chain
ROUTE = {
    0: (212,1005116,4170055,[0,1]),
    1: (145,1004584,4163974,[2]),
    2: (145,2001592,4092602,[8]),
    3: (146,1005017,4154609,[14]),
    5: (145,1005156,4184530,[40]),
    255: (212,1005012,4147225,[51,52]),
}


def require(ok, label):
    if not ok:
        raise ValueError('65879: '+label)


def read(name):
    return json.loads((QUESTS / name).read_bytes())


def script_allies():
    layout = read('../quest-battles/45.json')['allies']['layout']
    encounter = read('../encounters/e28-arr-qb/qb-45.json')
    require(encounter['x_encounter']['questBattleId']==45, 'ally encounter')
    fighters = [a for a in encounter['separate']['allies'] if a['role']=='ally']
    require(len(fighters)==4, 'ally count excluding non-combat ENpc')
    for level,base,name_id,role in [(4098743,964,994,'tank'),(4098744,965,1007,'damage'),
                                    (4098745,966,1005,'damage'),(4098749,963,993,'healer')]:
        pos, = [p for p in layout if p['levelRow']==level]
        ally, = [a for a in fighters if a['levelRow']==level]
        candidate = pos['nameCandidate']
        require((pos['levelType'],pos['territoryTypeId'],pos['bnpcBaseId'])==(9,275,base) and
                (ally['status'],ally['bnpcBaseId'],ally['bnpcNameId'])==('bound',base,name_id) and
                (candidate['bnpcNameId'],candidate['displayNameTC'])==(name_id,ally['name']) and
                candidate['sapphireNameMatchesTcSheet'] and pos['position']==ally['position'] and
                pos['param']==ally['param'], 'ally '+str(level))
        yield dict(param=pos['param'],levelRow=level,bnpcBaseId=base,position=pos['position'],yaw=pos['yaw'],
                   bnpcNameId=name_id,name=ally['name'],wave=1,role=role,nameplateCheck='OPEN',
                   evidenceTier=candidate['tier'],encounterStatus=ally['status'])


def battle():
    source = Path(__file__).resolve().parents[1] / 'arr-city-rules/qb45-trial.json'
    data = json.loads(source.read_bytes())
    b, = data['battles']
    require((b['questId'],b['questBattleId'],b['promptSeq'],b['battleSeq'],b['promptScene'],
             b['territoryTypeId'],b['hostTerritoryId'],b['cfc'])==(65879,45,2,2,8,275,145,339), 'QB45')
    require(b['start']['levelRow']==4098710 and len(b['enemies'])==22 and
            all(e['status']=='bound' for e in b['enemies']), 'battle placement and bindings')
    actor, = b['promptActors']
    require((actor['kind'],actor['id'])==('eobj',2001592), 'prompt actor')
    actor['levelRow'] = 4092602
    b.update(requestKind=10,resultSequence=3,sequenceBasis='INFERRED wait-site prompt and request kind. Only a win advances.')
    b['scriptAllies'] = list(script_allies())
    b['allyBasis'] = ('45.json allies.layout plus e28-arr-qb/qb-45.json separate.allies. '
                      'Encounter bound, layout name candidates REFERENCE, nameplates OPEN. '
                      'Wave 1 and roles including sergeant healing are gameplay adaptations.')
    b['sources'].append('data/original-client/encounters/e28-arr-qb/qb-45.json separate.allies')
    data.update(generatedBy='work/codex/takeover3/arr-ifrit/route.py from arr-city-rules/qb45-trial.json',
                switch='Opt-in 65879 trial only. Prompt timing and enemy nameplates OPEN.')
    return data


def entrance(layout):
    duty = read('../duties/cfc-56.json')['duty']
    require((duty['cfc'],duty['instanceContentRow'],duty['territoryType'],duty['dawnContentRow'],
             duty['unlock']['msqQuest']['id'])==(56,20001,1045,203,65879), 'CFC56')
    node, = [n for n in layout[146]['eobjs'] if n['instanceId']==4374408]
    obj = node['eobjBaseId']
    handler = rd('EObj',{obj}).rows[obj]['Column0']
    guide = rd('ArrayEventHandler',{handler}).rows[handler]['Column0']
    content = rd('InstanceContentGuide',{guide}).rows[guide]['Column0']
    require((obj,handler,guide,content)==(2002688,854624,1900561,20001), 'entrance handler chain')
    return dict(territoryId=146,eobjId=obj,levelRow=4374408,position=node['position'],yaw=node['yaw'],
                arrayEventHandler=handler,instanceContentGuide=guide,instanceContentId=content,cfcId=56)


def build():
    q = read('e27-gap-cap-1/65879.json')
    doc = read('scenes/65879.json')
    sheet = read('../../story/msq/quests/65879.json')
    script = read('../../story/scenes/65879.json')
    scenes = {s['scene']:s['steps'] for s in script['scenes']}
    defs = script['defines']
    layout = {a:read(f'../npcs/{a}.json') for a in (145,146,212)}
    require(q['questId']==doc['questId']==sheet['id']==script['questId']==65879 and
            q['requirements']['previous']==[65808] and q['level']==20, 'identity')
    require([(s['seq'],s['type']) for s in q['steps']]==[(0,'accept'),(1,'talk'),(2,'wait-at-location'),
            (3,'talk'),(4,'quest-battle'),(5,'talk'),(255,'report')], 'source sequences')
    require(defs['QUESTBATTLE0']['value']==45 and defs['INSTANCEDUNGEON0']['value']==20001 and
            q['instances'][0]['cfcId']==56 and sheet['content']['questBattles'][0]['territoryIds']==[275],
            'instance identities')
    require(any(s['method']=='YesNoQuestBattle' and s['args']==[dict(define='QUESTBATTLE0')] for s in scenes[8])
            and any(s['method']=='LogMessageContentOpen' and s['args']==[dict(define='INSTANCEDUNGEON0')]
                    for s in scenes[14]), 'battle and duty prompts')
    require(any(s['method']=='QuestReward' for s in scenes[51]) and
            any(s.get('cutsceneIds')==[88] for s in scenes[52]) and
            any(s['method']=='QuestCompleted' for s in scenes[52]) and
            65879 in read('../../story/cutscenes/88.json')['playedByQuests'], 'report')
    steps = {s['seq']:s for s in q['steps']}
    todos = {t['completesSeq']:t['levelDetails'][0] for t in sheet['objectives']['todos']}
    require((todos[4]['territoryId'],todos[4]['levelId'])==(1045,4333228), 'duty area')
    steps[2].update(type='quest-battle',questBattleId=45)
    steps[4].update(type='instance-entry',dutyClearCfcId=56,targetEnpc=[],interactions=[],scenes=[])
    q.pop('e27gc1')
    q.update(questBattles=[dict(questBattleId=45,territoryIds=[275],promptScene=8)],
             sceneMapFile='trial/scenes/65879.json',trial=dict(switch='OF_QUEST_TRIAL',
             source='TC objectives, scripts, layout, EObj and instance guide, offline CheckIfrit',
             dutyEntrance=entrance(layout),unverified=['scene 8 wait timing and request kind','battle start and nameplates',
             'victory return points','duty entry and exit','reward cancellation and cutscene 88']))
    selected = []
    briefing, = [x for x in doc['interactions'] if x['sequence']==1 and x['actor']['id']==1004584]
    talk,prompt = briefing['scenes']
    require([talk['scene'],prompt['scene']]==[2,8] and prompt['startsQuestBattle']['questBattleId']==45,'prompt source')
    for seq,(area,actor,site,chain) in ROUTE.items():
        row = todos[seq] if seq else sheet['issuer']['placement']
        is_obj = seq==2
        node, = [n for n in layout[area]['eobjs' if is_obj else 'npcs'] if n['instanceId']==site]
        require((row['territoryId'],row['object'],row['levelId'])==(area,actor,site)
                and node['eobjBaseId' if is_obj else 'enpcBaseId']==actor and
                all(abs(a-b)<.001 for a,b in zip(row['position'],node['position'],strict=True)), 'site '+str(site))
        step = steps[seq]
        ref, = step['targetEobj' if is_obj else 'targetEnpc']
        require(ref['levelRow']==site and ref['territoryId']==area and
                ref['eobjId' if is_obj else 'enpcBaseId']==actor, 'target')
        it, = [x for x in doc['interactions'] if x['sequence']==seq and x['actor']['id']==actor]
        rule, = [x for x in step['interactions'] if x['actorId']==actor]
        require(defs[it['actor']['define']]['value']==actor, 'script actor')
        if is_obj:
            ref.update(position=node['position'],yaw=node['yaw'],layer=node['layer'],layoutInstanceId=site)
            require(it['trigger']=='interact-eobj' and it['actor']['listenerKind']=='eobj', 'wait object')
            it.pop('e25cCandidate',None)
        if seq in (1,2):
            part = prompt if is_obj else talk
            it.update(scenes=[part],stepType=step['type'],needsFadeOrZoneMove=is_obj,
                      basis=['Wait objective follows briefing. Only a QB45 win reaches captivity.'],
                      alignCost=None,label='INFERRED scene alignment, live timing OPEN')
            for x in (it,rule):
                x.update(headScene=part['scene'],playPlan=[dict(scene=part['scene'],playAfter=None,when=None)],
                         confidence='inferred-objective',startsQuestBattle=part['startsQuestBattle'],completesStep=not is_obj)
        it['placement'] = rule['placement'] = dict(territoryId=area,levelRow=site)
        require([s['scene'] for s in it['scenes']]==chain==[p['scene'] for p in it['playPlan']]
                and it['playPlan']==rule['playPlan'], 'scene chain '+str(seq))
        step['scenes'] = [{k:s[k] for k in ('scene','offer','accepted','reward','completed')} for s in it['scenes']]
        step['interactions'] = [rule]
        selected.append(it)
    used = {s['scene'] for x in selected for s in x['scenes']}
    doc.update(interactions=selected,unusedScenes=[dict(scene=n,role='outside trial') for n in sorted(scenes.keys()-used)],
               override='65879 trial only, duty credit by CFC 56, no optional listeners',alignCost=None)
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True)
    return [('trial/65879.json',q),('trial/scenes/65879.json',doc),('../quest-battles/instance-qb45.json',battle())]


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
    print('PASS 65879: wait 4092602, QB45 x22 + four wave-1 allies, captive 4154609, CFC56 guide 1900561, report 51/52')
