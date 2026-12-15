"""Opt-in 65588. No arguments verifies the trial in memory."""
import argparse
import json
from math import dist
from pathlib import Path

QUESTS = Path(__file__).resolve().parents[4] / 'data/original-client/quests'


def read(name):
    return json.loads((QUESTS / name).read_bytes())


def require(ok, what):
    if not ok:
        raise ValueError('65588: ' + what)


def build():
    q = read('e27-msq2x-24-25/65588.json')
    doc = read('e27-msq2x-24-25/scenes/65588.json')
    original = read('scenes/65588.json')
    sheet = read('../../story/msq/quests/65588.json')
    lua = read('../../story/scenes/65588.json')
    require(sheet['id']==lua['questId']==doc['questId']==q['questId']==65588 and q['level']==50 and
            q['requirements']['previous']==[66996] and
            [v['id'] for v in read('../../story/msq/quests/65589.json')['requirements']['previousQuests']]==[65588],
            'handoff')
    for rew in (q['rewards'],sheet['rewards']):
        require(rew['gil']==901 and rew['expFactor']==20 and not rew['items'] and
                [(r['itemId'],r['count']) for r in rew['optionalItems']]==[(7296,1),(7306,1),(7312,1),(5825,2)],
                'reward choices')
    scenes={r['scene']:r['steps'] for r in lua['scenes']}
    steps={s['seq']:s for s in q['steps']}
    require(list(steps)==doc['sequences']==[0,1,2,255],'sequence')
    for method,index in [('QuestOffer',0),('QuestAccepted',1),('QuestReward',9),('QuestCompleted',9)]:
        require([i for i,v in scenes.items() if any(s['method']==method for s in v)]==[index],method)
    for i,speaker in [(1,'MINFILIA'),(2,'ALPHINAUD'),(4,'ILBERD'),(8,'ALPHINAUD')]:
        require({s['speakerKey'] for s in scenes[i] if s['method']=='Talk'}=={speaker},'speaker')
    for i,cid in [(6,606),(9,607)]:
        require([v['cutsceneIds'] for v in scenes[i] if v['method']=='PlayCutScene']==[[cid]],'cutscene')
    require([s['method'] for s in scenes[1] if s['method'] in ('FadeIn','FadeOut','Skip')]==
            ['FadeIn','FadeOut','Skip'] and scenes[1][-2]['args']==[dict(define='SKIP_FINALIZE_AUTO_FADEIN')],
            'offer fade')
    require([s['method'] for s in scenes[9] if s['method'] in ('FadeIn','FadeOut','QuestReward')]==
            ['FadeOut','FadeIn','QuestReward'],'reward fade')
    old,=[v for v in original['interactions'] if v['headScene']==6]
    require(old['actor']['id']==1009960 and old['sequence']==1,'original conflict')
    # Actor order is measured, but assigning consecutive scene numbers to it is an inference.
    hooks=[r for r in lua['hooks']['IsAcceptEvent']['steps'] if r['args']==[True]]
    order=[(1,1),(1,0),(1,2),(1,3),(2,2),(2,3),(2,1),(255,4),(255,2),(255,5)]
    for i,(hook,(seq,idx)) in enumerate(zip(hooks,order,strict=True),2):
        cond=hook['condition']
        phase='FINISH' if seq==255 else seq
        require(f'== SEQ_{phase} and' in cond and cond.endswith(f'p3 == ACTOR{idx}'),'listener')
        if i in (5,7):
            require([s['method'] for s in scenes[i]]==['return'] and scenes[i][0]['args']==[],'empty')
            continue
        it,=[v for v in doc['interactions'] if v['headScene']==i]
        require(it['sequence']==seq and it['actor']['id']==lua['defines'][f'ACTOR{idx}']['value'],'actor order')
    require([t['targets'][0]['id'] for t in sheet['objectives']['todos']]==[1010078,1009959,1008700],
            'objective targets')
    plans={0:(1008969,4725177,[0,1]),1:(1010078,5033980,[2]),2:(1009959,5041518,[6]),255:(1008700,4620906,[9])}
    layouts={zone:read(f'../npcs/{zone}.json')['npcs'] for zone in (351,130)}
    for seq,(aid,key,plan) in plans.items():
        zone=351 if seq!=255 else 130
        step=steps[seq]
        npc,=step['targetEnpc']
        row,=[v for v in layouts[zone] if v['enpcBaseId']==aid and v['instanceId']==key]
        require(npc['enpcBaseId']==aid and npc['territoryId']==zone and npc['levelRow']==key and
                dist(row['position'],npc['position'])<.01,'layout')
        rule,=[r for r in step['interactions'] if r['completesStep']]
        it,=[r for r in doc['interactions'] if r['sequence']==seq and r['completesStep']]
        require(rule['actorId']==it['actor']['id']==aid and it['playPlan']==rule['playPlan'] and
                [v['scene'] for v in rule['playPlan']]==plan==[v['scene'] for v in it['scenes']],'route')
        it['placement']=rule['placement']=dict(territoryId=zone,levelRow=key)
        if seq==0:
            when=rule['playPlan'][1]['when']
            require((when['returnIndex'],when['op'],when['value'])==(0,'==',1),'offer guard')
        if seq in (2,255):
            require(it['scenes'][0]['cutscenes'][0]['id']==(606 if seq==2 else 607),'cutscene binding')
    for key in ('needsTestGrant','prerequisitesInList','e27-msq2x-24-25'):
        q.pop(key,None)
    q.update(sceneMapFile='trial/scenes/65588.json',gates=[],capabilities=[],sceneDispatch='inferred',
             trial=dict(switch='OF_SCRIBE',requires='OF_QUEST_TRIAL=65588',
                        source='e27-msq2x-24-25, TC quest objectives, NPC layouts and Lua IsAcceptEvent',
                        contract=['Require 66996. Ilberd 1009959 advances only at sequence 2 scene 6.',
                                  'Only scene 9 reports. Scenes 5 and 7 are empty handlers.'],
                        unverified=['Scene 6 alignment inferred from listener order. Live 606/607 transitions OPEN.',
                                    'Scene 1 ends with fade-out and auto fade-in skip flag. Live recovery OPEN.']))
    doc.update(override='Trial only. Inferred e27 alignment, with real prerequisite 66996.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True)
    return {'trial/65588.json':q,'trial/scenes/65588.json':doc}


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
    print('PASS 65588: listener order, four placements, cutscenes 606/607, rewards. Live OPEN.')
