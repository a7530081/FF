"""Opt-in 66993. No arguments verifies the trial in memory."""
import argparse
from itertools import permutations
import json
from math import dist
from pathlib import Path

QUESTS = Path(__file__).resolve().parents[4] / 'data/original-client/quests'


def read(name):
    return json.loads((QUESTS / name).read_bytes())


def require(ok, what):
    if not ok:
        raise ValueError('66993: ' + what)


def build():
    q = read('e27-msq2x-21-23/66993.json')
    doc = read('e27-msq2x-21-23/scenes/66993.json')
    lua = read('../../story/scenes/66993.json')
    sheet = read('../../story/msq/quests/66993.json')
    source, = [v for v in read('definitions-e25d.json')['quests'] if v['questId']==66993]
    require(sheet['id']==lua['questId']==doc['questId']==q['questId']==66993 and q['level']==50 and
            q['requirements']['previous']==[66992] and
            [v['id'] for v in read('../../story/msq/quests/66994.json')['requirements']['previousQuests']]==[66993],
            'handoff')
    for rew in (q['rewards'],sheet['rewards']):
        require(rew['gil']==5000 and rew['expFactor']==20 and not rew['items'] and not rew['optionalItems'],'reward')
    steps = {v['seq']:v for v in q['steps']}
    require(list(steps)==doc['sequences']==[*range(10),255], 'steps')
    scenes = {r['scene']:r['steps'] for r in lua['scenes']}
    for method,index in [('QuestOffer',0),('QuestAccepted',1),('QuestReward',38),('QuestCompleted',38)]:
        require([i for i,v in scenes.items() if any(s['method']==method for s in v)]==[index],method)
    require([i for i,v in scenes.items() if any(s['method']=='FadeOut' for s in v)]==[1,35],'fade')
    menu,=[s for s in scenes[14] if s['method']=='Menu']
    require(len(menu['texts'])==4 and [v['args'] for v in scenes[14] if v['method']=='return']==[[]],'menu')
    require([s['cutsceneIds'] for s in scenes[36] if s['method']=='PlayCutScene']==[[538]]
            and doc['unusedScenes']==[dict(scene=36,role='cutscene')],'unassigned cutscene')
    groups={2:([3,4,6,8,10],['RIOL','REYNER','CARVALLAIN','RHOSWEN','HNAANZA']),
            5:([14,15,17,19],['LAURENTIUS','ALIANNE','CEINGULED','URSANDEL']),
            8:([26,27,29,31,33],['WILRED','OURCEN','SYNTGOHT','LANDEBERT','YELLOWMOON'])}
    heads={0:0,1:2,3:12,4:13,6:22,7:25,9:35,255:38}
    layouts={z:read(f'../npcs/{z}.json')['npcs'] for z in (351,129,128,133,132,131)}
    zones=[351,129,128,128,133,133,132,131,131,131,351]
    actors=[0,1,2,7,8,9,14,15,16,15,0]
    speakers={i:{v['speakerKey'] for v in values if v['method']=='Talk'} for i,values in scenes.items()}
    for original,(seq,step),zone,actor in zip(source['steps'],steps.items(),zones,actors,strict=True):
        require(original['seq']==seq and original['targetEnpc']==step['targetEnpc'],'source targets')
        expected,keys=groups[seq] if seq in groups else ([heads[seq]],['ALPHINAUD'])
        enabled=[r for r in step['interactions'] if r['completesStep']]
        require([v['headScene'] for v in enabled]==expected,'first talks')
        for offset,(npc,rule,key) in enumerate(zip(step['targetEnpc'],enabled,keys,strict=True)):
            aid=npc['enpcBaseId']
            require(aid==rule['actorId']==lua['defines'][f'ACTOR{actor+offset}']['value']
                    and npc['territoryId']==zone,'actor order')
            row,=[v for v in layouts[zone] if v['enpcBaseId']==aid and v['instanceId']==npc['levelRow']]
            require(dist(npc['position'],row['position'])<.01,'NPC placement')
            it,=[v for v in doc['interactions'] if v['sequence']==seq and v['actor']['id']==aid]
            require(it['playPlan']==rule['playPlan'] and it['confidence']==rule['confidence'] and
                    [p['scene'] for p in it['playPlan']]==([0,1] if seq==0 else [expected[offset]])
                    and it['completesStep'] and key in speakers[expected[offset] or 1],'speaker')
            rule['placement']=it['placement']=dict(territoryId=zone,levelRow=npc['levelRow'])
            if seq in groups:
                head=rule['headScene']
                repeat=None if head in (3,14,26) else head+1
                require(rule.get('repeatScene')==repeat and (repeat is None or speakers[repeat]=={key}),'repeat')
        if seq in groups:
            count=len(expected)
            todo,=step['todos']
            counter=lua['hooks']['GetTodoArgs']['steps'][seq]
            require(counter['condition'].endswith(f'p2 == {seq-1}') and
                    counter['args']==[{'expr':'p1:GetQuestUI8AL(p0:GetQuestId())'},count] and
                    todo['counter']=='UI8AL' and todo['counterMax']==todo['qty']==
                    sheet['objectives']['todos'][seq-1]['qty']==count,'counter')
            # Data-only replay. Candidate order may vary. Duplicate visits never add another bit.
            bits={v['actorId']:1<<i for i,v in enumerate(enabled)}
            for order in permutations(bits):
                mask=0
                for i,aid in enumerate(order,1):
                    mask |= bits[aid]
                    require((mask|bits[aid]).bit_count()==i,'distinct visits')
                require(mask==(1<<count)-1,'city completion')
    require([r['headScene'] for step in steps.values() for r in step['interactions']
             if not r['completesStep']]==[21,23,24,37],'ambient scenes')
    for key in ('needsTestGrant','prerequisitesInList','e27'):
        q.pop(key,None)
    q.update(sceneMapFile='trial/scenes/66993.json',gates=[],capabilities=[],sceneDispatch='inferred',
             trial=dict(switch='OF_RECRUITMENT',requires='OF_QUEST_TRIAL=66993',
                        source='e27-msq2x-21-23, TC quest objectives, NPC layouts, Lua defines and GetTodoArgs',
                        contract=['Require 66992. Count first visits only. UI8AL totals 5, 4, 5 by city.',
                                  'Scene 14 menu resolves locally. Only scene 38 reports.'],
                        unverified=['INFERRED speaker mapping by actor order and romanisation. Repeat playback disabled.',
                                    'Live fade recovery for scenes 1 and 35, menu selection and scene 36 timing OPEN.',
                                    'Cutscene 538 not automatically played.']))
    doc.update(override='Trial only. INFERRED e27 first visits. No repeated or ambient dialogue advances.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True)
    return {'trial/66993.json':q,'trial/scenes/66993.json':doc}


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
    print('PASS 66993: 14 first visits, 264 city orders, quest chain, menu, reward. Live OPEN.')
