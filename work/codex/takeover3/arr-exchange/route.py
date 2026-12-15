"""Rebuild the opt-in ManFst208 scene overlay without altering playable or source maps."""
import argparse
import json
from pathlib import Path

QUESTS = Path(__file__).resolve().parents[4] / 'data/original-client/quests'
OUTPUT = QUESTS / 'trial/scenes/65808.json'


def read(name):
    return json.loads((QUESTS / name).read_bytes())


def require(ok, label):
    if not ok:
        raise ValueError('65808: ' + label)


def build():
    doc = read('scenes/65808.json')
    sheet = read('../../story/msq/quests/65808.json')
    script = read('../../story/scenes/65808.json')
    cut = read('../../story/cutscenes/83.json')
    variables, = [q for q in read('quest-vars.json')['quests'] if q['questId']==65808]
    require(doc['questId']==sheet['id']==script['questId']==65808 and
            doc['nativeId']==sheet['nativeId']==script['nativeId']=='ManFst208_00272' and
            [q['id'] for q in sheet['requirements']['previousQuests']]==[66110], 'identity')
    require(doc['sequences']==[0,1,255] and doc['sapphireReferenceChain']=={'1':[2],'3':[4]} and
            doc['unusedScenes']==[dict(scene=2,role='cutscene')], 'source scene map changed')
    offer, exchange, report = doc['interactions']
    scenes = {s['scene']:s['steps'] for s in script['scenes']}
    defs = script['defines']
    require([x['method'] for x in scenes[2]]==['BeginCutScene','PlayCutScene','EndCutScene','return']
            and scenes[2][-1]['args']==[] and scenes[2][1]['cutsceneIds']==[83]
            and scenes[2][1]['args']==[dict(define='CUT_MANFST20810')]
            and defs['CUT_MANFST20810']['value']==cut['cutsceneId']==83
            and 65808 in cut['playedByQuests'] and scenes[2][1]['cutsceneLines']==[len(cut['lines'])]
            and [r['cutsceneId'] for r in sheet['cutscenes']]==[83], 'cutscene')
    require(any(x['method']=='QuestAccepted' for x in scenes[0]) and
            any(x['method']=='QuestReward' for x in scenes[4]) and
            any(x['method']=='QuestCompleted' for x in scenes[4]), 'offer and reward')

    for it,seq,npc,area,site in ((offer,0,1005116,212,4170055),
                                 (exchange,1,1001425,141,2465082),
                                 (report,255,1005116,212,4170055)):
        if seq==0:
            row = sheet['issuer']['placement']
        else:
            todo, = [x for x in sheet['objectives']['todos'] if x['completesSeq']==seq]
            row, = todo['levelDetails']
        node, = [n for n in read(f'../npcs/{area}.json')['npcs'] if n['instanceId']==site]
        require((row['levelId'],row['territoryId'],row['object'],row['levelType'])==(site,area,npc,8)
                and it['sequence']==seq and it['actor']['id']==node['enpcBaseId']==npc==defs[it['actor']['define']]['value']
                and all(abs(a-b)<.001 for a,b in zip(row['position'],node['position'],strict=True)), 'NPC placement')
        it['placement'] = dict(territoryId=area,levelRow=site)

    # NpcTrade returns success only on confirmation. Never play the cutscene on cancellation.
    when = report['playPlan'][1]['when']
    require((when['returnIndex'],when['op'],when['value'])==(0,'==',1), 'report gate')
    exchange['playPlan'].append(dict(scene=2,playAfter=1,when=when))
    exchange['scenes'].append(dict(scene=2,role='cutscene',returns=[dict(cond=None,args='[]')],
        isCutscene=True,cutscenes=[dict(define='CUT_MANFST20810',id=83)],fadeOutWithoutFadeIn=False,
        hasFade=False,handsOverItems=False,startsQuestBattle=None,speakers=[],talkLines=0,
        offer=False,accepted=False,reward=False,completed=False,empty=False))
    exchange['hasCutscene'] = True
    exchange['basis'].append('PlayCutScene 83 and reference chain 1 to 2, inferred on successful trade')
    for it,head,key,item in ((exchange,1,'ITEM0',2000461),(report,3,'ITEM1',2000462)):
        trade, = [x for x in scenes[head] if x['method']=='NpcTrade']
        require(any(x['method']=='return' and x.get('condition')==f"ret#{trade['id']} == 1"
                    and x['args']==[dict(result=trade['id'])] for x in scenes[head]), 'trade result')
        require(it['headScene']==head and it['handsOverItems'] and
                [p['scene'] for p in it['playPlan']]==[s['scene'] for s in it['scenes']]==[head,head+1]
                and it['playPlan'][1]['playAfter']==head, 'chain')
        # Both items are declared at report. Only the returned item should be held.
        state, = [x for x in variables['seqs'] if x['seq']==it['sequence']]
        require([(v['eventItemId'],v['var'],v['seed']) for v in state['items']]==
                [(2000461,'UI8BH',int(head==1)),(2000462,'UI8BL',int(head==3))], 'exchange counters')
        trade_item, = [x for x in it['tradeItems'] if x['define']==key]
        source, = [x for x in sheet['itemsUsed'] if x['instruction']==key]
        require(source['eventItemId']==defs[key]['value']==trade_item['eventItemId']==item, 'event item')
        it['tradeItems'] = [dict(trade_item,count=1)]
        it['basis'].append('Exchange objective and inferred held count from quest-vars')
    doc.update(unusedScenes=[],override='65808 trial only, exchange counts and cutscene timing not live-confirmed')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True)
    return doc


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    check = parser.parse_args().check
    output = json.dumps(build(),ensure_ascii=False,indent=1)+'\n'
    if check:
        require(OUTPUT.read_text(encoding='utf-8')==output, 'stale trial overlay')
    else:
        OUTPUT.write_bytes(output.encode('utf-8'))
    print('PASS 65808: 1 -> 2 (cutscene 83), 3 -> 4 (reward), one event item per trade')
