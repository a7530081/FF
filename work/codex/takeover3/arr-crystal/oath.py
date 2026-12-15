# Offline oath trial. Without options, check source evidence in memory only.
import argparse
import json
from math import dist
from pathlib import Path

QUESTS = Path(__file__).resolve().parents[4] / 'data/original-client/quests'


def read(name):
    return json.loads((QUESTS / name).read_bytes())


def require(ok, what):
    if not ok:
        raise ValueError('65965: ' + what)


def build():
    gap=read('e27-gap-order-1/65965.json')
    q=gap['definition']
    doc=read('scenes/65965.json')
    lua=read('../../story/scenes/65965.json')
    sheet=read('../../story/msq/quests/65965.json')
    require(q['questId']==sheet['id']==doc['questId']==lua['questId']==65965 and
            q['level']==sheet['requirements']['classJobLevel']==50 and q['requirements']['categoryId']==142 and
            q['requirements']['previous']==[v['id'] for v in sheet['requirements']['previousQuests']]==[65905]
            and len(q['gates'])==1 and 'order-dp' in q['gates'][0],'handoff')
    for rewards in (q['rewards'],sheet['rewards']):
        require(rewards['gil']==7000 and rewards['expFactor']==20 and not rewards['items']
                and not rewards['optionalItems'],'rewards')
    defs={k:v.get('value') for k,v in lua['defines'].items()}
    scenes={s['scene']:s['steps'] for s in lua['scenes']}
    for method,index in [('QuestOffer',0),('QuestAccepted',1),('PlayQuestGimmickReaction',6),('QuestReward',13),('QuestCompleted',13)]:
        require([i for i,v in scenes.items() if any(s['method']==method for s in v)]==[index],method)
    require([s['args'] for s in scenes[0] if s['method']=='return']==[[1],[0],[]] and
            all([s['args'] for s in scenes[i] if s['method']=='return']==[[]] for i in [1,6,7]),'scene returns')
    pin,=gap['e27']['pinnedRows']
    chain,=gap['e27']['continuations']
    require((pin['seq'],pin['actorId'],pin['headScene'],chain['after'],chain['scene'])==(1,2005045,6,6,7),
            'continuation candidate')
    require([s['method'] for s in scenes[7]]==['BeginCutScene','PlayCutScene','EndCutScene','return'] and
            [(i,v['cutsceneIds']) for i,seq in scenes.items() for v in seq if v['method']=='PlayCutScene']
            ==[(7,[734]),(14,[749])] and defs['CUT_SCENE_N_01']==734,'cutscenes')
    require(not any(k.startswith('EVENT_ACTION') for k in defs),'review action')
    steps={s['seq']:s for s in q['steps']}
    require(list(steps)==doc['sequences']==[0,1,255] and [s['type'] for s in steps.values()]==
            ['accept','interact-eobj','report'],'steps')
    require([t['id'] for s in sheet['objectives']['sequences'] if s['seq']==1
             for t in s['listeners'] if t['role']=='target']==[2005045],'target')
    layout={i:read(f'../npcs/{i}.json') for i in (156,351)}
    marker,=[v for v in layout[156]['eobjs'] if v['eobjBaseId']==defs['EOBJECT0']==2005045
             and v['layer']=='QST_GaiUse508']
    obj,=steps[1]['targetEobj']
    require(marker['instanceId']==obj['levelRow']==5580959 and obj['territoryId']==156 and
            obj['eobjId']==2005045 and dist(marker['position'],obj['position'])<.01 and
            dict(questId=65965,seq=1,role='target') in marker['questUses'],'marker placement')
    obj.update(layoutInstanceId=marker['instanceId'],position=marker['position'],yaw=marker['yaw'],
               layer=marker['layer'],evidence='TC listener and QST_GaiUse508')
    steps[1].update(eventActionId=0,areaRows=[])
    route=[(0,351,1011000,5580856,[0,1]),(1,156,2005045,5580959,[6]),(255,351,1010897,5579058,[13])]
    active=[]
    roles={s['scene']:s['role'] for it in doc['interactions'] for s in it['scenes']}
    roles.update({s['scene']:s['role'] for s in doc['unusedScenes']})
    for seq,zone,actor,row,plan in route:
        st=steps[seq]
        rule,=[v for v in st['interactions'] if v['completesStep']]
        it,=[v for v in doc['interactions'] if v['sequence']==seq and v['completesStep']]
        require(it['actor']['id']==rule['actorId']==actor and it['playPlan']==rule['playPlan'] and
                [v['scene'] for v in rule['playPlan']]==plan and [v['scene'] for v in it['scenes']]==plan,'actor scenes')
        if seq==1:
            require(roles[7]==roles[14]=='cutscene' and {v['scene'] for v in doc['unusedScenes']}=={7,14},
                    'unbound scenes')
            extra=dict(it['scenes'][0],scene=7,role='cutscene',isCutscene=True,hasFade=False,
                       cutscenes=[dict(define='CUT_SCENE_N_01',id=734)])
            extra.pop('suggestedSceneFlags',None)
            it['scenes'].append(extra)
            it.update(basis=pin['evidence']+[chain['label']])
            for entry in (it,rule):
                entry.update(confidence='e27-inferred',hasCutscene=True)
                entry['playPlan'].append(dict(scene=7,playAfter=6,when=None))
        else:
            npc,=st['targetEnpc']
            ref,=[v for v in layout[zone]['npcs'] if v['instanceId']==row and v['enpcBaseId']==actor]
            require(npc['levelRow']==row and npc['enpcBaseId']==actor and npc['territoryId']==zone and
                    dist(npc['position'],ref['position'])<.01,'npc placement')
        if seq ==0:
            tail=it['playPlan'][-1]
            gate=tail['when']
            require(tail['playAfter']==plan[0] and (gate['returnIndex'],gate['op'],gate['value'])==(0,'==',1),'consent')
        if seq in (1,255):
            fades=[v['method'] for v in scenes[plan[0]] if v['method'] in ('FadeIn','FadeOut')]
            require(fades and fades[-1]=='FadeOut','fade')
            it['scenes'][0]['fadeOutWithoutFadeIn']=True
            it['needsFadeOrZoneMove']=True
        rule['placement']=it['placement']=dict(territoryId=zone,levelRow=row)
        st['interactions']=[rule]
        st['scenes']=[{k:v[k] for k in ('scene','offer','accepted','reward','completed')} for v in it['scenes']]
        active.append(it)
    doc['interactions']=active
    used={s['scene'] for it in active for s in it['scenes']}
    doc['unusedScenes']=[dict(scene=i,role=roles[i]) for i in sorted(scenes) if i not in used]
    doc.update(override='OF_OATH only. Scene 7 inferred after 6. Leave 14 unassigned.')
    require(doc['readiness']['stepsWithOrderDpOnly']==[1],'alignment')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True,stepsWithOrderDpOnly=[])
    require(q['capabilities']==['eobj-interact','scene-zone-move'],'capabilities')
    q.update(sceneMapFile='trial/scenes/65965.json',gates=[],sceneDispatch='inferred',
             capabilities=q['capabilities']+['cutscene'],
             trial=dict(switch='OF_OATH',requires='OF_QUEST_TRIAL=65965',source='TC objectives, layouts, scenes, gap-order-1',
                        unverified=['Scene 6 to 7 inferred. No measured event action or cast time.',
                                    'Check reward fade 13. Scene 14 (749) unassigned.']))
    return {'trial/65965.json':q,'trial/scenes/65965.json':doc}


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
    print('PASS 65965: marker 5580959, 6 to 7 inferred, 14 OPEN. Live OPEN.')
