"""Rebuild the opt-in 66156 trial from local quest, scene and Level data."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
QUESTS = ROOT / 'data/original-client/quests'
sys.path.insert(0, str(ROOT / 'work/quest-data'))
import common as C

STAGES = {0:(1003929,3967311,0), 1:(1005136,4175947,1), 2:(2001657,4101645,2),
          3:(2001658,4101646,5), 4:(1005136,4175947,9), 5:(1003969,4101683,12),
          255:(1003929,3967311,16)}


def read(name):
    return json.loads((QUESTS/name).read_bytes())


def require(ok, reason):
    if not ok:
        raise ValueError('66156: '+reason)


def build():
    q, = [x for x in read('definitions-e25d.json')['quests'] if x['questId']==66156]
    doc = read('scenes/66156.json')
    sheet = read('../../story/msq/quests/66156.json')
    script = read('../../story/scenes/66156.json')
    require(q['questId']==doc['questId']==sheet['id']==script['questId']==66156 and
            q['nativeId']==sheet['nativeId']==script['nativeId']=='SubWil112_00620' and
            q['level']==18 and q['requirements']['previous']==[66155] and
            q['capabilities']==['eobj-interact'],'identity')
    require([(s['seq'],s['type']) for s in q['steps']]==list(zip(STAGES,
            ['accept','talk','interact-eobj','interact-eobj','talk','talk','report'])),'objective order')
    require([(t['completesSeq'],t['targets'][0]['id'],t['levelDetails'][0]['territoryId'],
              t['levelDetails'][0]['levelId']) for t in sheet['objectives']['todos']]==[
                  (seq,actor,145,site) for seq,(actor,site,_) in STAGES.items() if seq],'objective sites')
    require([(x['itemId'],x['count']) for x in q['rewards']['optionalItems']]==[(3039,1),(27666,1),(5825,5)],'choices')
    defs = script['defines']
    hooks = script['hooks']
    scenes = {s['scene']:s['steps'] for s in script['scenes']}
    require(defs['ITEM0']['value']==2000517 and defs['EVENT_ACTION_SEARCH']['value']==1 and
            all(row['items']==[dict(define='ITEM0',eventItemId=2000517,var='UI8BH')] for row in doc['eventItemVars'])
            and len(doc['eventItemVars'])==7,'carried item')
    require(any(h['args']==[True] and h['condition'].endswith('== SEQ_2 and p3 == ITEM0')
                for h in hooks['IsEventItemUsable']['steps']),'item hook')
    require(any(h['method']=='Inventory' and h['args']==[True] for h in scenes[2]) and
            all([h['method'] for h in scenes[ix]]==['return'] for ix in [3,5]),'inventory and empty scenes')
    require(all(any(s['method']==m for s in scenes[ix]) for ix,m in
                [(0,'QuestOffer'),(0,'QuestAccepted'),(16,'QuestReward'),(16,'QuestCompleted')]),'offer/report')
    levels=C.S.read(C.EXD,'Level',C.SCHEMAS['Level'])
    require(not any(r['Object']==1003968 and r['Territory']==145 for r in levels.values()),'review optional ACTOR2')
    for seq,(actor,site,scene) in STAGES.items():
        row=levels[site]
        require((row['Territory'],row['Object'])==(145,actor),'Level '+str(site))
        step=next(s for s in q['steps'] if s['seq']==seq)
        if seq in (2,3):
            refs=step['targetEobj']
            require(row['Type']==45 and row['Yaw']==0 and len(refs)==(2 if seq==2 else 1)
                    and all(r==refs[0] for r in refs) and refs[0]['eobjId']==actor and refs[0]['levelRow']==site and
                    refs[0]['position']==[round(row[k],3) for k in 'XYZ'],'object '+str(site))
            step['targetEobj']=[dict(refs[0],yaw=row['Yaw'])]
            require(any(h['args']==[True] and h['condition'].endswith(f'== SEQ_{seq} and p3 == EOBJECT{seq-2}')
                        for h in hooks['IsAcceptEvent']['steps']),'object hook')
        else:
            require([(p['enpcBaseId'],p['territoryId'],p['levelRow']) for p in step['targetEnpc']]==
                    [(actor,145,site)],'NPC '+str(site))
        rows=[it for it in doc['interactions'] if it['sequence']==seq]
        for it,rule in zip(rows,step['interactions'],strict=True):
            require(it['actor']['id']==rule['actorId']==defs[it['actor']['define']]['value'] and
                    it['playPlan']==rule['playPlan'] and it['headScene']==rule['headScene'] and
                    it['completesStep']==rule['completesStep'],'interaction')
        # The empty second listener for the same site is not independent progress.
        if seq==2:
            require([(r['actor']['id'],r['headScene']) for r in rows[:2]]==[(actor,2),(actor,3)],'duplicate handler')
            doc['interactions'].remove(rows[1])
            step['interactions'].pop(1)
            doc['unusedScenes'].append(dict(scene=3,role='empty-handler'))
        it,=[it for it in doc['interactions'] if it['sequence']==seq and it['completesStep']]
        rule,=[r for r in step['interactions'] if r['completesStep']]
        require(it['actor']['id']==actor and it['headScene']==scene and
                [r['scene'] for r in it['playPlan']]==[scene],'credit '+str(seq))
        it['placement']=rule['placement']=dict(territoryId=145,levelRow=site)
    q.update(sceneMapFile='trial/scenes/66156.json',trial=dict(switch='OF_QUEST_TRIAL',
        source='TC Level, ToDo, IsAcceptEvent, Inventory and IsEventItemUsable',
        unverified=['empty handler 3 timing','scene 5 search confirmation','ACTOR2 placement','scene 16 cutscene']))
    return [('trial/66156.json',q),('trial/scenes/66156.json',doc)]


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    check=parser.parse_args().check
    for name,obj in build():
        path=QUESTS/name
        text=json.dumps(obj,ensure_ascii=False,indent=1)+'\n'
        if check:
            require(path.read_text(encoding='utf-8')==text,'stale '+name)
        else:
            path.write_bytes(text.encode())
    print('PASS 66156: seven steps, two distinct placements, one inventory item, three reward choices')
