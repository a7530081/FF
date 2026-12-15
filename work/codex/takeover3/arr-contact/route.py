"""Rebuild the opt-in 66251 interaction map using local data only."""
import argparse
from copy import deepcopy
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
QUESTS=ROOT/'data/original-client/quests'


def read(rel):
    return json.loads((QUESTS/rel).read_bytes())


def require(ok,label):
    if not ok:
        raise ValueError('first contact: '+label)


def build():
    q,=[r for r in read('definitions-e25d.json')['quests'] if r['questId']==66251]
    doc=read('scenes/66251.json')
    sheet=read('../../story/msq/quests/66251.json')
    script=read('../../story/scenes/66251.json')
    layout=read('../npcs/152.json')
    require(q['questId']==doc['questId']==script['questId']==sheet['id']==66251 and
            q['nativeId']==doc['nativeId']==script['nativeId']==sheet['nativeId'] and q['requirements']['previous']==[66246]
            and q['level']==21 and q['capabilities']==['emote'],'identity')
    require([(s['seq'],s['type']) for s in q['steps']]==[(0,'accept'),(1,'talk'),(2,'talk'),(3,'use-emote'),(255,'report')]
            and q['steps'][3]['emoteIds']==[11],'steps')
    require(q['rewards']['gil']==1109 and [(i['itemId'],i['count']) for i in q['rewards']['optionalItems']]
            ==[(4576,3),(4577,3),(4578,3)],'reward choices')
    require([script['defines'][k]['value'] for k in ('ACTOR0','ACTOR1','ACTOR2','ITEM0','ITEM1','SEQ_0_ACTOR0_LQ')]
            ==[1000540,1006188,1000580,2000573,2000574,90],'script roles')
    trade=[dict(define=t['instruction'],eventItemId=t['eventItemId'],name=t['name'],count=1) for t in sheet['itemsUsed']]
    require([i['eventItemId'] for i in trade]==[2000573,2000574] and
            all([(i['eventItemId'],i['var']) for i in v['items']]==[(2000573,'UI8BH'),(2000574,'UI8BL')][:1 if v['sequence']==0 else 2]
                for v in doc['eventItemVars']),'gift counters')
    scenes={s['scene']:s['steps'] for s in script['scenes']}
    require(set(scenes)=={0,2,3,4,5,6,7,8,9,90},'scene ids')
    for n,method in [(0,'QuestOffer'),(90,'QuestAccepted'),(7,'NpcTrade'),(9,'QuestReward'),(9,'QuestCompleted'),(9,'CancelNpcTrade')]:
        require(any(x['method']==method for x in scenes[n]),method)
    for n in range(2,9):
        require({x['speakerKey'] for x in scenes[n] if x.get('speakerKey')}=={'AMELAIN' if n==2 else 'KOMUXIO'},'speaker '+str(n))
    require(scenes[8][-1]['args']==[] and any(x.get('condition')=='ret#9 == 1' for x in scenes[7]),'trade return')
    mapped={it['headScene']:it for it in doc['interactions']}
    rules={it['headScene']:it for step in q['steps'] for it in step['interactions']}
    require(set(mapped)==set(rules)=={0,2,4,5,6,9} and {s['scene'] for s in doc['unusedScenes']}=={3,7,8,90},'source bindings')
    descriptors={n:x['scenes'][0] for n,x in mapped.items()}
    for n,role in [(3,'talk'),(7,'item-hand-over'),(8,'talk'),(90,'accepted')]:
        lines=scenes[n]
        desc=deepcopy(descriptors[4])
        desc.update(scene=n,role=role,accepted=n==90,handsOverItems=n==7,
                    returns=[dict(cond=x.get('condition'),args=json.dumps(x['args'])) for x in lines if x['kind']=='return'],
                    speakers=sorted({x['speakerKey'] for x in lines if x.get('speakerKey')}),
                    talkLines=sum(x['kind']=='talk' for x in lines),
                    hasFade=any(x['method'] in ('FadeIn','FadeOut') for x in lines),
                    fadeOutWithoutFadeIn=any(x['method']=='FadeOut' for x in lines) and not any(x['method']=='FadeIn' for x in lines))
        descriptors[n]=desc
    # Slot 2 is a normal conversation; slot 3 is the target of the emote.
    # The relative order of the two greeting lines is inferred from the journal.
    slots=next(x for x in sheet['objectives']['sequences'] if x['seq']==3)['listeners']
    require([(x['id'],x['role']) for x in slots]==[(1000580,'present'),(1000580,'target')],'dance listeners')
    plans=[(1000540,2339530,[(0,[0,90],None,True)]),
           (1006188,4249560,[(2,[2],0,True)]),
           (1000580,1146516,[(4,[3],1,True)]),
           (1000580,1146516,[(5,[4],2,False),(5,[5],3,False),(6,[6],3,False)]),
           (1000580,1146516,[(9,[7,8,9],4,True)])]
    doc['interactions']=[]
    for step,(actor,site,chains) in zip(q['steps'],plans):
        seq=step['seq']
        npc,=step['targetEnpc']
        placed,=[r for r in layout['npcs'] if r['instanceId']==site and r['enpcBaseId']==actor]
        require((npc['territoryId'],npc['enpcBaseId'],npc['levelRow'])==(152,actor,site) and
                max(abs(a-b) for a,b in zip(npc['position'],placed['position']))<.01,'NPC placement')
        if seq:
            todo,=[x for x in sheet['objectives']['todos'] if x['completesSeq']==seq]
            require(todo['levels']==[site],'objective site')
        step.update(interactions=[],scenes=[])
        for source,chain,row,complete in chains:
            it=deepcopy(mapped[source])
            rule=deepcopy(rules[source])
            require(it['actor']['id']==rule['actorId']==actor,'actor')
            it['actor']['listenerRow']=row
            plan=[dict(scene=n,playAfter=chain[i-1] if i else None,
                       when=dict(returnIndex=0,op='==',value=1) if n in (90,8) else None)
                  for i,n in enumerate(chain)]
            for record in (it,rule):
                record.update(headScene=chain[0],playPlan=plan,completesStep=complete,
                              confidence='inferred-script-role',placement=dict(territoryId=152,levelRow=site),
                              handsOverItems=seq==255,tradeItems=trade if seq==255 else [])
            it.update(scenes=[descriptors[n] for n in chain],basis=['TC listener, speaker and decoded method; timing inferred'])
            step['interactions'].append(rule)
            doc['interactions'].append(it)
            if complete:
                step['scenes'].extend({key:desc[key] for key in ('scene','offer','accepted','reward','completed')} for desc in it['scenes'])
    q.update(trial=dict(switch='OF_QUEST_TRIAL',source='TC ToDo, listeners, layout, decoded scenes and event items',
                        unverified=['3 initial vs 4 reminder','emote replies 5 and 6','gift trade and scene 8 to 9',
                                    'camera and final fades in scenes 90 and 9']),
             sceneMapFile='trial/scenes/66251.json',gates=[])
    doc.update(unusedScenes=[],alignCost=None,override='Trial only. Initial and repeat lines, emote replies and trade order inferred.')
    doc['readiness'].update(stepsWithOrderDpOnly=[],mappedForPlay=False,mappedButUnconfirmed=True)
    return {'trial/66251.json':q,'trial/scenes/66251.json':doc}


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    check=parser.parse_args().check
    for name,value in build().items():
        path=QUESTS/name
        text=json.dumps(value,ensure_ascii=False,indent=1)+'\n'
        if check:
            require(path.read_text(encoding='utf8')==text,'stale '+name)
        else:
            path.write_bytes(text.encode())
    print('PASS 66251: 0/90, 2, 3, reminder 4, dance 5/6, trade and reward 7/8/9')
