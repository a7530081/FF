"""65856 opt-in trial. Pair the checked scene join with the existing trade generator."""
import argparse
import json
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[4]
QUESTS = ROOT / 'data/original-client/quests'


def read(name):
    return json.loads((QUESTS/name).read_bytes())


def require(ok, reason):
    if not ok:
        raise ValueError('65856: '+reason)


def upgrade(q):
    candidate = read('e27-gap-data-5/65856.json')
    doc = read('e27-gap-data-5/scenes/65856.json')
    sheet = read('../../story/msq/quests/65856.json')
    script = read('../../story/scenes/65856.json')
    require(q['questId']==candidate['questId']==doc['questId']==sheet['id']==65856 and
            q['requirements']['previous']==[65843], 'route')
    require(q['capabilities']==['hand-over','quest-battle','hand-over-multi'], 'closed tokens')
    expected = [(0,1001578,0),(1,1002947,2),*( (2,1002948+i,3+3*i) for i in range(4) ),
                (2,1002947,15),(3,1002947,16),(4,1002955,17),(6,1002947,27),(255,1001353,28)]
    require([x['seq'] for x in q['steps']]==[0,1,2,3,4,5,6,255], 'order')
    for st,other in zip(q['steps'],candidate['steps'],strict=True):
        require(dict(st,interactions=[])==dict(other,interactions=[]), 'definition mismatch')
        st['interactions'] = [i for i in other['interactions'] if i['headScene'] not in (18,26)]
    # Exclude the empty handler and the unplaced cutscene trigger until measured.
    q['steps'][4]['targetEobj']=[]
    doc['interactions']=[i for i in doc['interactions'] if i['headScene'] not in (18,26)]
    doc['sequences']=sorted({i['sequence'] for i in doc['interactions']})
    require([(i['sequence'],i['actor']['id'],i['headScene']) for i in doc['interactions']]==expected==
            [(st['seq'],i['actorId'],i['headScene']) for st in q['steps'] for i in st['interactions']],
            'scene correspondence')
    scenes={x['scene']:x['steps'] for x in script['scenes']}
    for i in q['steps'][2]['interactions'][:4]:
        require(i['tradeItems'][0]['eventItemId']==sheet['itemsUsed'][0]['eventItemId']==2000239 and
                any(r['method']=='NpcTrade' for r in scenes[i['headScene']]), 'cookie trade')
    todos={r['completesSeq']:r for r in sheet['objectives']['todos']}
    for seq,actor,level in [(3,1002947,3815997),(4,1002955,3817007),(6,1002947,3815997)]:
        point,=todos[seq]['levelDetails']
        target,=q['steps'][seq]['targetEnpc']
        require((point['object'],point['levelId'],point['territoryId'])==
                (target['enpcBaseId'],target['levelRow'],target['territoryId'])==(actor,level,141),'target')
    lines={x['key']:x['text'] for x in sheet['text']['dialogue']}
    for head,key,phrase in [(15,'WYSTAN_000_40','餅乾'),(16,'WYSTAN_000_50','已經回家'),
                            (27,'WYSTAN_000_90','救命恩人'),(27,'WYSTAN_000_98','莫莫蒂')]:
        require(phrase in lines[key] and any(r['method']=='Talk' and
                r['args'][2].get('define','').endswith('_'+key) for r in scenes[head]),'speaker and journal')
    battle,=sheet['content']['questBattles']
    require([r['method'] for r in scenes[17]]==['YesNoQuestBattle','return','return'] and
            scenes[17][0]['args'][0]['define']==battle['instruction']=='QUESTBATTLE0' and
            battle['questBattleId']==q['steps'][5]['questBattleId']==18 and battle['territoryIds']==[248]
            and q['steps'][4]['interactions'][0]['startsQuestBattle']['questBattleId']==18, 'QB18 prompt')
    require(q['receiver']['enpcBaseId']==1001353 and {'QuestReward','QuestCompleted'}<=
            {x['method'] for x in scenes[28]}, 'report')
    post,=[i for i in doc['interactions'] if i['headScene']==27]
    post.update(confidence='join',basis=['INFERRED from WYSTAN_000_90 rescue and _98 Momodi referral; ToDo 6 Level 3815997'])
    q['steps'][6]['interactions'][0]['confidence']='join'
    doc['readiness'].update(stepsWithOrderDpOnly=[],mappedButUnconfirmed=True,mappedForPlay=False)
    doc['override']=dict(trial=True,cookieBattle=18,excludedScenes=[18,26],source='e27-gap-data-5 plus post-battle dialogue')
    q['sceneMapFile']='trial/scenes/65856.json'
    q['trial'].update(cookieBattle=18,source=doc['override']['source'],order='INFERRED')
    q['trial']['unverified']+=['prompt and victory timing','post-battle dialogue','cutscene 26 trigger']
    return doc


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    gen=runpy.run_path(str(ROOT/'work/e26/tools/build_trade_multi.py'))
    files=gen['build']()
    for name in ('trial/65856.json','trial/scenes/65856.json'):
        path=QUESTS/name
        raw=gen['text'](files[str(path)]).encode()
        if args.check:
            require(path.read_bytes()==raw,'stale '+name)
        else:
            path.write_bytes(raw)
    print('PASS 65856 four trades, report 16, prompt 17, QB18, post-battle 27 and reward 28')
