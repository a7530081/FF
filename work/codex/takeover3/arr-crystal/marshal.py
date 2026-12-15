"""Opt-in 65624. No arguments verifies the trial in memory."""
import argparse
import json
from math import dist
from pathlib import Path

QUESTS = Path(__file__).resolve().parents[4] / 'data/original-client/quests'


def read(name):
    return json.loads((QUESTS / name).read_bytes())


def require(ok, what):
    if not ok:
        raise ValueError('65624: ' + what)


def check_battle():
    placement=read('../quest-battles/e27-4/qb-101.json')
    encounter=read('../encounters/e28-arr-qb/qb-101.json')
    require(placement['questBattleId']==encounter['x_encounter']['questBattleId']==101 and
            placement['territory']['territoryTypeId']==encounter['territory']['territoryType']==410 and
            placement['territory']['cfc']==387 and placement['levelSync']['questBattle']==50 and
            placement['start']['position'] is None,'battle map and unknown start')
    # e27 calls all BNpc placements enemies. e28 separates companion parameters.
    rows={v['placement']['levelRow']:v for v in placement['enemies']}
    require(len(rows)==len(placement['enemies'])==44,'battle placement count')
    groups={}
    for group in encounter['ambient']:
        base=group['bnpcBase']['value']
        name=group['bnpcName']['id']['value']
        for pt in group['points']:
            row=rows.pop(pt['instanceId'])
            level=row['placement']['levelSheet']
            require(level['territory']==410 and level['object']==base and level['position']==pt['position']
                    and level['yaw']==pt['rotationRad'] and row['param']==pt['param']
                    and 'COMPANION' not in pt['param'] and name and pt['wave']==row['wave'],'enemy placement')
            if pt['instanceId']==5068285:
                require((base,name)==(3506,3112),'Roaille candidate')
            groups[pt['wave']]=groups.get(pt['wave'],0)+1
    require(groups=={'group-C':4,'group-E':24,'group-I':1,'group-M':3,'group-R':1} and
            len(rows)==11 and 5068285 not in rows,'enemy groups')
    for helper in encounter['separate']['helpers']:
        row=rows.pop(helper['levelRow'])
        level=row['placement']['levelSheet']
        require(row['param']==helper['param'] and row['param'].startswith('INIT_POP_COMPANION_') and
                level['territory']==410 and level['object']==helper['bnpcBaseId'] and
                level['position']==helper['position'],'helper placement')
    require(not rows,'all placements accounted for')
    return groups


def build():
    q, = [v for v in read('definitions-e25d.json')['quests'] if v['questId']==65624]
    doc=read('scenes/65624.json')
    lua=read('../../story/scenes/65624.json')
    sheet=read('../../story/msq/quests/65624.json')
    gap=read('e27-gap-data-6/65624.json')['definition']
    require(sheet['id']==lua['questId']==doc['questId']==gap['questId']==65624 and
            q['level']==50 and q['requirements']['previous']==[65623],'identity')
    for rew in (q['rewards'],sheet['rewards']):
        require(rew['gil']==2000 and rew['expFactor']==20 and not rew['optionalItems'] and
                [(i['itemId'],i['count']) for i in rew['items']]==[(31701,1)],'reward')
    scenes={r['scene']:r['steps'] for r in lua['scenes']}
    for method,index in [('QuestOffer',0),('QuestAccepted',1),('YesNoQuestBattle',6),('FadeOut',6),
                         ('QuestReward',11),('QuestCompleted',12)]:
        require([i for i,v in scenes.items() if any(s['method']==method for s in v)]==[index],method)
    require(scenes[6][0]['args']==[dict(define='QUESTBATTLE0')] and
            lua['defines']['QUESTBATTLE0']['value']==q['questBattles'][0]['questBattleId']==101 and
            scenes[6][2]['method']=='FadeOut' and scenes[6][2]['condition']=='ret#0' and
            scenes[6][3]['args']==[dict(result=0)],'conditional fade and QB prompt')
    director=lua['hooks']['IsAcceptDirectorResult']['steps']
    require([v['args'] for v in director]==[[True],[False],[]] and
            director[0]['condition'].endswith('== SEQ_3 and p3 == DIRECTOR_RESULT_ID_QUEST_BATTLE_1'),
            'director gate')
    require(scenes[11][-2]['args']==[dict(result=6),dict(expr='ret#6[1]')] and
            scenes[12][1]['cutsceneIds']==[626],'reward result then completion')
    steps={s['seq']:s for s in q['steps']}
    src={s['seq']:s for s in gap['steps']}
    require(list(steps)==[0,1,2,3,255] and not steps[2]['interactions'] and
            any('藍霧營地' in v.get('text','') and '北邊' in v['text'] for v in scenes[5]) and
            '北邊' in steps[3]['journalText'],'handoff')
    require(not any('SEQ_2' in v.get('condition','') for v in lua['hooks']['IsAcceptEvent']['steps']),
            'review seq2 listener if event gate changes')
    it,=[v for v in doc['interactions'] if v['actor']['id']==1010046]
    require([v['scene'] for v in it['scenes']]==[5,6],'merged scenes')
    missing,=[v for v in doc['noScene'] if v['sequence']==2]
    doc['noScene'].remove(missing)
    actor=missing['actor']
    require(actor['id']==1010533 and actor['define']=='ACTOR3','Bluefog listener')
    actor.update(listenerRow=3,condition=[0,0])
    a=dict(it,sequence=2,actor=actor,needsFadeOrZoneMove=False,nextSequenceOnComplete=3,
           scenes=it['scenes'][:1],startsQuestBattle=None)
    doc['interactions'].insert(doc['interactions'].index(it),a)
    it['scenes']=it['scenes'][1:]
    doc['sequences']=list(steps)
    for seq,item in [(2,a),(3,it)]:
        steps[seq]['interactions']=src[seq]['interactions']
        rule,=[v for v in steps[seq]['interactions'] if v['completesStep']]
        rule['confidence']='e27-inferred'
        item.update(confidence=rule['confidence'],basis=[rule['e27']['basis']],alignCost=None,
                    headScene=rule['headScene'],playPlan=rule['playPlan'])
    require(it['startsQuestBattle']['questBattleId']==rule['startsQuestBattle']['questBattleId']==101
            and it['scenes'][0]['fadeOutWithoutFadeIn'],'prompt')
    layouts={z:read(f'../npcs/{z}.json')['npcs'] for z in (351,147)}
    expected={0:(1008969,4725177,[0,1]),1:(1010045,5041832,[2]),2:(1010533,5110417,[5]),
              3:(1010046,5041818,[6]),255:(1010063,5041822,[11,12])}
    for seq,(actor,key,plan) in expected.items():
        zone=351 if seq<2 else 147
        st=steps[seq]
        npc,=st['targetEnpc']
        rule,=[v for v in st['interactions'] if v['completesStep']]
        item,=[v for v in doc['interactions'] if v['sequence']==seq and v['completesStep']]
        row,=[v for v in layouts[zone] if v['instanceId']==key and v['enpcBaseId']==actor]
        require(any(h.get('questId')==65624 for h in row['handlers']) and
                dist(npc['position'],row['position'])<.01 and npc['levelRow']==key and
                npc['territoryId']==zone and npc['enpcBaseId']==rule['actorId']==item['actor']['id']==actor,
                'NPC layout')
        if seq:
            obj,=[v for v in sheet['objectives']['sequences'] if v['seq']==seq]
            require([v['id'] for v in obj['listeners'] if v['role']=='target']==[actor],'target')
        require(rule['playPlan']==item['playPlan'] and
                [v['scene'] for v in rule['playPlan']]==[v['scene'] for v in item['scenes']]==plan,'mapping')
        rule['placement']=item['placement']=dict(territoryId=zone,levelRow=key)
        if seq==255:
            for r in (rule,item):
                r['playPlan'][1]['when']=dict(returnIndex=0,op='==',value=1,meaning='reward accepted')
    q.update(sceneMapFile='trial/scenes/65624.json',gates=[],capabilities=[],sceneDispatch='inferred',
             trial=dict(switch='OF_MARSHAL',requires='OF_QUEST_TRIAL=65624',enemyGroups=check_battle(),
                        source='TC objectives, NPC layouts, Lua, e27-gap-data-6, e27-4 and e28-arr-qb QB101',
                        contract=['Scene 5 in Bluefog, separate 6 prompt at the refinery. Only successful QB101 advances to 255.',
                                  'Scene 11 reward confirmation before 12 (626). Eleven companions excluded from 33 enemy placements.'],
                        unverified=['Seq 2 has a listener and NPC handler but no IsAcceptEvent branch. Clickability OPEN.',
                                    'Prompt fade, reward return encoding, battle start and return location need live confirmation.',
                                    'Placement groups are not wave timing. Names, helper roles, victory and failure criteria OPEN.']))
    doc.update(override='Trial only. Split Ilberd talks and require positive reward reply.')
    doc['readiness'].update(stepsWithoutMapping=[],mappedForPlay=False,mappedButUnconfirmed=True)
    return {'trial/65624.json':q,'trial/scenes/65624.json':doc}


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
    print('PASS 65624: 5 / 6, QB101 33+11, conditional 11 to 12. Live OPEN.')
