"""Rebuild opt-in camp trials from the supplied quest, script, layout and TC Level data."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
QUESTS = ROOT / 'data/original-client/quests'
sys.path.insert(0, str(ROOT / 'work/quest-data'))
import common as C

GIVER = (1003929, 3967311)
STAGES = {
    66157: {0:(*GIVER,[0,1]), 1:(1003976,4102003,[2]), 2:(1003975,4102002,[9]), 255:(*GIVER,[17])},
    66158: {0:(*GIVER,[0]), 1:(1003977,4102113,[1]), 2:(2001410,3975264,[2]),
            3:(1003977,4102113,[6,7]), 4:(1004323,4102116,[8,9]), 5:(1003978,4102115,[13]), 255:(*GIVER,[17])}
}


def require(ok, label):
    if not ok:
        raise ValueError('camp: '+label)


def read(rel):
    return json.loads((QUESTS/rel).read_bytes())


def rescue(q, doc, defs, scenes, levels):
    step=q['steps'][2]
    require(step['type']=='kill' and q['capabilities']==['event-enemies'],'original rescue step')
    require([(k['eventEnemy']['levelRow'],k['bnpcBaseId'],k['bnpcNameId']) for k in step['kills']]
            ==[(4102012,18,1218),(4102013,19,1219)],'enemy rows')
    for i in range(2):
        row=levels[4102012+i]
        require((row['Type'],row['Object'],row['Territory'])==(9,18+i,145) and
                defs['ENEMY'+str(i)]['value']==4102012+i,'enemy Level')
    trigger,=[r for r in read('range-triggers.json')['rows'] if r['questId']==66157]
    row=levels[4102016]
    require(defs['EVENTRANGE0']['value']==4102016 and (row['Type'],row['Territory'])==(49,145)
            and (trigger['seq'],trigger['levelRow'],trigger['territory'],trigger['shape'],trigger['levelRadius'])
            ==(2,4102016,145,'cylinder',6) and trigger['centre']==[round(row[k],3) for k in 'XYZ'],'ambush')
    # The alignment put OURCEN on an unplaced listener and CHILD on the rescue.
    # Use the ToDo actor and the speaking role. Only the host can confirm the rescue.
    byscene={it['headScene']:it for it in doc['interactions']}
    require(any(x.get('speakerKey')=='OURCEN' for x in scenes[9]) and
            any(x.get('speakerKey')=='CHILD' for x in scenes[10]) and
            byscene[10]['actor']['id']==1003975 and byscene[9]['actor']['id']==1003974,'review rescue scene')
    rescue=byscene[10]
    rule,=[r for r in step['interactions'] if r['actorId']==1003975]
    for obj in [rule,rescue]:
        obj.update(headScene=9, playPlan=byscene[9]['playPlan'], completesStep=True,confidence='inferred-speaker')
    rescue.update(scenes=byscene[9]['scenes'],stepType='station-proof',nextSequenceOnComplete=255,
                  basis=['ACTOR6 ToDo and OURCEN speaker, inferred after both defeats'])
    doc['interactions']=[byscene[0],byscene[2],rescue,byscene[17]]
    doc['unusedScenes'].extend(dict(scene=n,role='unverified listener') for n in [7,8,10,16])
    q['steps'][1]['interactions']=[r for r in q['steps'][1]['interactions'] if r['actorId']==1003976]
    q['trial']['eventEnemies']=step['kills']
    step.update(interactions=[rule],type='station-proof',kills=[],targetEobj=[])
    q['capabilities']=[]
    q['trial']['unverified']=['scene 9 actor and timing','enemy nameplates and trigger','optional listeners 7,8,10,16']


def leaflet(q, doc, defs, scenes, levels):
    step=q['steps'][2]
    obj,=[o for o in read('../npcs/145.json')['eobjs'] if o['eobjBaseId']==2001410]
    row=levels[3975264]
    require(step['type']=='interact-eobj' and (obj['instanceId'],obj['layer'])==(3975264,'QST_SUBWIL_114') and
            levels[3975270]['Type']==51 and defs['EOBJECT0']['value']==2001410 and
            all(abs(row[k]-v)<.001 for k,v in zip('XYZ',obj['position'],strict=True)),'leaflet site')
    require(defs['ITEM0']['value']==2000390 and [s['method'] for s in scenes[2]]==['return'],'leaflet item')
    ref,=step['targetEobj']
    require(ref['eobjId']==2001410,'leaflet target')
    ref.update(territoryId=145,levelRow=3975264,layoutInstanceId=3975264,position=obj['position'],
               yaw=obj['yaw'],layer=obj['layer'],evidence='TC Level + matching layout, not search area 3975270')
    for seq,scene in [(3,6),(4,8)]:
        it,=[x for x in doc['interactions'] if x['headScene']==scene]
        require(it['sequence']==seq and [x['eventItemId'] for x in it['tradeItems']]==[2000390] and
                any(x['method']=='NpcTrade' for x in scenes[scene]),'leaflet trade')
    q['trial']['unverified']=['scene 2 search timing','two consecutive handovers']


def build():
    levels=C.S.read(C.EXD,'Level',C.SCHEMAS['Level'])
    for q in read('definitions-e25d.json')['quests']:
        id=q['questId']
        if id not in STAGES:
            continue
        doc=read(f'scenes/{id}.json')
        sheet=read(f'../../story/msq/quests/{id}.json')
        script=read(f'../../story/scenes/{id}.json')
        defs=script['defines']
        scenes={s['scene']:s['steps'] for s in script['scenes']}
        require(id==sheet['id']==script['questId']==doc['questId'] and q['nativeId']==script['nativeId']==sheet['nativeId']
                and q['level']==19 and q['requirements']['previous']==[id-1],'identity')
        require([s['seq'] for s in q['steps']]==list(STAGES[id]),'quest order')
        q.update(sceneMapFile=f'trial/scenes/{id}.json',trial=dict(switch='OF_QUEST_TRIAL',
                 source='TC Level, quest objectives, NPC and object layouts, static script roles'))
        (rescue if id==66157 else leaflet)(q,doc,defs,scenes,levels)
        for step in q['steps']:
            seq=step['seq']
            actor,site,chain=STAGES[id][seq]
            row=levels[site]
            require((row['Territory'],row['Object'],row['Type'])==(145,actor,45 if actor==2001410 else 8),'site '+str(site))
            if seq:
                todo,=[t for t in sheet['objectives']['todos'] if t['completesSeq']==seq]
                require(todo['levelDetails'][0]['levelId']==(3975270 if actor==2001410 else site),'ToDo site')
            if actor!=2001410:
                require([(r['enpcBaseId'],r['levelRow']) for r in step['targetEnpc']]==[(actor,site)],'NPC')
            it,=[r for r in doc['interactions'] if r['sequence']==seq and r['completesStep']]
            rule,=[r for r in step['interactions'] if r['completesStep']]
            require(it['actor']['id']==rule['actorId']==actor==defs[it['actor']['define']]['value'] and
                    it['playPlan']==rule['playPlan'] and [p['scene'] for p in it['playPlan']]==chain==
                    [s['scene'] for s in it['scenes']],'route '+str((id,seq)))
            it['placement']=rule['placement']=dict(territoryId=145,levelRow=site)
        require(any(s['method']=='QuestReward' for s in scenes[17]),'reward')
        yield f'trial/{id}.json',q
        yield f'trial/scenes/{id}.json',doc


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    check=parser.parse_args().check
    rows=list(build())
    require(len(rows)==4,'expected two quest and two scene files')
    for name,obj in rows:
        path=QUESTS/name
        text=json.dumps(obj,ensure_ascii=False,indent=1)+'\n'
        if check:
            require(path.read_text(encoding='utf-8')==text,'stale '+name)
        else:
            path.write_bytes(text.encode())
    print('PASS camp: range 4102016, two distinct enemies, rescue scene 9 inferred, leaflet 3975264, two trades')
