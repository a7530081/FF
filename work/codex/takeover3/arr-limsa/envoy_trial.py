"""Generate only the opt-in ManSea200 route from TC listeners and script metadata."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'work/original-client-run'))
from envoy_scenes import project

QUESTS = ROOT / 'data/original-client/quests'


def read(path):
    return json.loads((QUESTS/path).read_bytes())


def require(ok, message):
    if not ok:
        raise ValueError('66082: '+message)


def build():
    q, = [row for row in read('definitions-e25d.json')['quests'] if row['questId']==66082]
    script = read('../../story/scenes/66082.json')
    doc = project(read('scenes/66082.json'), script, q)
    require(q['requirements']['previous']==[66081], 'prerequisite')
    require([s['seq'] for s in q['steps']]==[*range(9),255], 'route order')
    scene_steps = {s['scene']:s['steps'] for s in script['scenes']}
    targets = {
        0:(1002694,4087076,198,[0,1]), 1:(1000972,1673081,128,[3]),
        2:(1002695,4081477,128,[4]), 3:(2001668,4103500,128,[7,8]),
        4:(1002830,4081627,132,[11]), 5:(1000460,3854439,133,[16,17,18]),
        6:(1000106,1141020,132,[24]), 7:(2001671,4103572,132,[29,30]),
        8:(1004336,4087565,130,[35]), 255:(1001821,2621121,131,[42,43,44,45])
    }
    selected = []
    for step in q['steps']:
        seq = step['seq']
        actor, site, zone, plan = targets[seq]
        row, = [r for r in doc['interactions'] if r['sequence']==seq and r['actor']['id']==actor]
        flight = seq in (3,7)
        if flight:
            obj, = [r for r in step['targetEobj'] if r.get('levelRow')]
            require((obj['eobjId'],obj['levelRow'],obj['territoryId'])==(actor,site,zone), 'boarding site')
            require(row['pendingArrival']==dict(levelRow=site, origin=zone, destination=targets[seq+1][2])
                    and not row['completesStep'], 'arrival must be confirmed by host')
            # Per-instance Y rotations from s1t1 and f1t1 planner.lgb, same convention as build_npcs_world.
            bg, yaw = {4103500:('s1t1',0.0),4103572:('f1t1',-4.7922134e-05)}[site]
            path = ROOT / 'state/conversion-cache/territories' / bg / 'scene/layers/planner.json'
            if path.is_file():
                marker, = [x for x in json.loads(path.read_bytes())['markers'] if x.get('InstanceId')==site]
                require(marker['type']=='EventObject' and marker['nativeData']['ParentData']['BaseId']==actor
                        and marker['layer']=='QST_MAN200' and marker['transform']['rotation'][1]==yaw
                        and [round(x,3) for x in marker['position']]==obj['position'], 'boarding transform')
            obj.update(layoutInstanceId=site,layer='QST_MAN200',yaw=round(yaw,6))
            step.update(type='envoy-flight',targetEobj=[obj])
        else:
            npc, = step['targetEnpc']
            require((npc['enpcBaseId'],npc['levelRow'],npc['territoryId'])==(actor,site,zone), 'target')
            step['targetEobj']=[]
        if seq in (4,8):
            # The order-only mapping points at a desk agent or cabin crew, not the greeting guard.
            key = 'SERPENT' if seq==4 else 'FLAMEA'
            head = plan[0]
            lines = [x['textKey'] for x in scene_steps[head] if x['kind']=='talk']
            require(lines and all('_'+key+'_' in x for x in lines), 'guard greeting')
            require(script['defines']['ACTOR'+str(seq)]['value']==actor, 'guard listener')
            row.update(headScene=head,scenes=[dict(scene=head,role='talk',isCutscene=False,
                       cutscenes=[],handsOverItems=False,startsQuestBattle=None,talkLines=len(lines))],
                       playPlan=[dict(scene=head,playAfter=None,when=None)],hasCutscene=False,
                       completesStep=True,nextSequenceOnComplete=5 if seq==4 else 255,
                       basis=['INFERRED: first greeting, '+key])
        if seq in (5,255):
            item = 2000458 if seq==5 else 2000459
            require([i['eventItemId'] for i in row['tradeItems']]==[item], 'letter recipient')
            if seq==5:
                step['type']='deliver-item'
        require([s['scene'] for s in row['playPlan']]==[s['scene'] for s in row['scenes']]==plan, 'scene order')
        step['scenes']=[]
        fields = ('trigger','headScene','confidence','playPlan','hasCutscene','handsOverItems',
                  'tradeItems','startsQuestBattle','completesStep')
        step['interactions']=[dict(actorId=actor,actorName=row['actor']['name'],**{k:row[k] for k in fields})]
        selected.append(row)
        if seq==0:
            guide, = [r for r in doc['interactions'] if r['sequence']==0 and r['actor']['id']==1001029]
            require(guide['headScene']==2 and not guide['completesStep'], 'room guide')
            selected.append(guide)
    doc['interactions']=selected
    q.update(sceneMapFile='trial/scenes/66082.json',capabilities=['cutscene','hand-over'],
             trial=dict(switch='OF_QUEST_TRIAL',source='definitions-e25d.json + envoy_scenes.project',
                        order='INFERRED',unverified=['guard greetings','boarding and arrival timing',
                                                    'fare gates','cutscene fades']))
    return [('trial/66082.json',q),('trial/scenes/66082.json',doc)]


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    check = parser.parse_args().check
    for name, obj in build():
        path = QUESTS / name
        text = json.dumps(obj, ensure_ascii=False, indent=1)+'\n'
        if check:
            require(path.read_text(encoding='utf-8')==text, 'stale '+name)
        else:
            path.write_bytes(text.encode())
    print('PASS 66082 two boarding sites, guard scenes 11/35, ITEM0/ITEM1 and report')
