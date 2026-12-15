"""Opt-in 65899. No arguments verifies the trial in memory."""
import argparse
import json
from math import dist
from pathlib import Path

QUESTS = Path(__file__).resolve().parents[4] / 'data/original-client/quests'


def read(name):
    return json.loads((QUESTS / name).read_bytes())


def require(ok, what):
    if not ok:
        raise ValueError('65899: ' + what)


def build():
    q, = [v for v in read('definitions-e25d.json')['quests'] if v['questId']==65899]
    gap=read('e27-gap-cap-2/65899.json')
    doc=read('scenes/65899.json')
    lua=read('../../story/scenes/65899.json')
    sheet=read('../../story/msq/quests/65899.json')
    require(q=={k:v for k,v in gap.items() if k!='e27'} and
            sheet['id']==lua['questId']==doc['questId']==65899 and
            q['level']==sheet['requirements']['classJobLevel']==50 and
            q['requirements']['previous']==[v['id'] for v in sheet['requirements']['previousQuests']]==[65625]
            and q['requirements']['categoryId']==142 and not q['gates'],'identity and requirements')
    for rew in (q['rewards'],sheet['rewards']):
        require(rew['gil']==802 and rew['expFactor']==20 and not rew['optionalItems'] and
                not rew['items'] and not rew.get('systemRewards'),'reward')

    duties=[(59,292,20004),(60,293,20005),(61,294,20006)]
    require([(v['cfcId'],v['territoryId'],v['instanceContentId']) for v in
             sheet['content']['instanceContent']]==duties and
            [(v['cfcId'],v['territoryId']) for v in q['instances']]==[v[:2] for v in duties] and
            not q['questBattles'] and q['capabilities']==['cutscene','instance-duty'],'three content links')
    for cfc,zone,content in duties:
        row=read(f'../duties/blk-duty-bosses/boss-{cfc}.json')
        require((row['cfc'],row['territoryType'],row['instanceContentRow'])==(cfc,zone,content),'duty identity')
    require([(s['seq'],s['type']) for s in q['steps']]==[(0,'accept'),(1,'talk'),(255,'report')] and
            doc['sequences']==[0,1,255],'no instance-entry steps')

    scenes={r['scene']:r['steps'] for r in lua['scenes']}
    for method,index in [('QuestOffer',0),('QuestAccepted',1),('QuestReward',6),('QuestCompleted',6)]:
        require([i for i,v in scenes.items() if any(s['method']==method for s in v)]==[index],method)
    require(scenes[0][2]['args']==[1] and scenes[0][2]['condition']=='ret#1' and
            scenes[1][1]['cutsceneIds']==[694] and scenes[1][-1]['args']==[] and
            scenes[6][10]['condition']=='ret#9' and scenes[6][11]['args']==[dict(result=9),dict(expr='ret#9[1]')],
            'offer, acceptance and conditional reward')
    require([v['method'] for v in scenes[3] if v['method'] in ('FadeIn','FadeOut')]==['FadeIn','FadeOut']
            and scenes[3][-1]['args']==[],'Riol fade')
    layouts={z:read(f'../npcs/{z}.json')['npcs'] for z in (351,145)}
    expected={0:(0,1008969,4725177,[0,1]),1:(2,1010844,5580789,[3]),255:(4,1010845,5572612,[6])}
    for st in q['steps']:
        seq=st['seq']
        slot,actor,key,plan=expected[seq]
        zone=145 if seq==255 else 351
        npc,=st['targetEnpc']
        rule,=[v for v in st['interactions'] if v['completesStep']]
        item,=[v for v in doc['interactions'] if v['sequence']==seq and v['completesStep']]
        row,=[v for v in layouts[zone] if v['instanceId']==key and v['enpcBaseId']==actor]
        require(any(h.get('questId')==65899 for h in row['handlers']) and
                dist(npc['position'],row['position'])<.01 and npc['levelRow']==key and
                npc['territoryId']==zone and npc['enpcBaseId']==rule['actorId']==item['actor']['id']==actor
                and lua['defines'][f'ACTOR{slot}']['value']==actor,'NPC layout')
        if seq:
            obj,=[v for v in sheet['objectives']['sequences'] if v['seq']==seq]
            require([v['id'] for v in obj['listeners'] if v['role']=='target']==[actor],'target')
        require(rule['playPlan']==item['playPlan'] and
                [v['scene'] for v in rule['playPlan']]==[v['scene'] for v in item['scenes']]==plan,'mapping')
        rule['placement']=item['placement']=dict(territoryId=zone,levelRow=key)
        if seq==0:
            follow=rule['playPlan'][1]
            require(follow['playAfter']==0 and follow['when']==dict(returnIndex=0,op='==',value=1,
                    meaning='offer accepted'),'positive offer')
    q.update(sceneMapFile='trial/scenes/65899.json',sceneDispatch='inferred',
             trial=dict(switch='OF_PILLARS',requires='OF_QUEST_TRIAL=65899',
                        requiredClears=[v[0] for v in duties],
                        source='TC objectives, NPC placements, Lua, e27-gap-cap-2 and blk-duty-bosses',
                        contract=['Check all three previous clears before accepting. No duty advances a quest step.',
                                  'Scene 0 accepted, then 1 (694), 3 at Riol, 6 for the reward.'],
                        unverified=['The links are measured. Applying all three as acceptance conditions is inferred.',
                                    'Live clears, fade restoration after scene 3 and reward reply encoding OPEN.']))
    doc.update(override='Trial only. Quest.InstanceContent links treated as prerequisites.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True)
    return {'trial/65899.json':q,'trial/scenes/65899.json':doc}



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
    print('PASS 65899: 0 to 1, 3, 6. CFC 59/60/61 prerequisites inferred. Live OPEN.')
