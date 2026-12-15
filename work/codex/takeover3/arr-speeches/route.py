"""Rebuild the opt-in 66047 speech route from local TC data. Timing remains inferred."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
QUESTS = ROOT / 'data/original-client/quests'
sys.path.insert(0, str(ROOT/'work/quest-data'))
import common as C

# Base -> sequence, territory, Level, scene plan, ordered cutscenes.
ROUTE = {
    1005116: (0,212,4170055,[0,1],[89]),
    1003785: (1,140,3985698,[2],[]),
    1001029: (2,129,4054953,[10,11],[92,153]),
    2001690: (2,133,4106969,[7],[91,152]),
    2001691: (2,131,4106943,[9],[90,151]),
    1005122: (255,212,4170056,[33],[]),
}


def require(ok, label):
    if not ok:
        raise ValueError('66047: '+label)


def read(name):
    return json.loads((QUESTS/name).read_bytes())


def build():
    q = read('e27-gap-data-4/66047.json')
    doc = read('scenes/66047.json')
    sheet = read('../../story/msq/quests/66047.json')
    script = read('../../story/scenes/66047.json')
    defs = script['defines']
    scenes = {s['scene']:s['steps'] for s in script['scenes']}
    require(q['questId']==sheet['id']==doc['questId']==script['questId']==66047 and
            q['requirements']['previous']==[65879] and q['level']==20, 'identity')
    require([(s['seq'],s['type']) for s in q['steps']]==[(0,'accept'),(1,'talk'),(2,'interact-eobj'),(255,'report')],
            'speech steps')
    vars_row, = [x for x in read('quest-vars.json')['quests'] if x['questId']==66047]
    flags, = [x for x in vars_row['seqs'] if x['seq']==2]
    require(flags['kind']=='per-target' and {(t['id'],t['var'],t['threshold']) for t in flags['targets']}==
            {(1001029,'UI8AL',1),(2001690,'UI8BH',1),(2001691,'UI8BL',1)}, 'independent flags')
    require(all([(s['method'],s['args']) for s in scenes[n]]==[('return',[])] for n in (6,8)),
            'previously empty lead-ins changed')
    require(any(s['method']=='YesNo' and s['id']==4 for s in scenes[10]) and
            any(s['method']=='return' and s['args']==[1] and s.get('condition')=='ret#4 == true' for s in scenes[10])
            and any(s['method']=='CancelEventScene' for s in scenes[10]), 'Limsa confirmation')
    require(any(s['method']=='QuestCompleted' for s in scenes[33]) and
            any(s.get('cutsceneIds')==[93] for s in scenes[34]), 'report and separate epilogue')
    levels = C.S.read(C.EXD,'Level',C.SCHEMAS['Level'])
    todos = {r['levelDetails'][0]['object']:r['levelDetails'][0] for r in sheet['objectives']['todos']}
    todos[1005116] = sheet['issuer']['placement']
    parts = {s['scene']:s for it in doc['interactions'] for s in it['scenes']}
    selected = []
    q.pop('e27-gap-data-4')
    q.update(sceneMapFile='trial/scenes/66047.json',trial=dict(switch='OF_QUEST_TRIAL',
             source='TC Level, ToDo, quest flags, speech dialogue and cutscene ids',
             unverified=['133 Level-only wait site and click','whether empty scenes 6/8 precede 7/9',
                         'last speech call and fade recovery','scene 34 (cutscene 93) trigger excluded']))
    for step in q['steps']:
        step['interactions'] = [r for r in step['interactions'] if r['completesStep']]
        step['scenes'] = []
    for base,(seq,area,site,chain,cuts) in ROUTE.items():
        step, = [s for s in q['steps'] if s['seq']==seq]
        rule, = [r for r in step['interactions'] if r['actorId']==base]
        obj = rule['trigger']=='interact-eobj'
        field = 'eobjId' if obj else 'enpcBaseId'
        ref, = [r for r in step['targetEobj' if obj else 'targetEnpc'] if r[field]==base]
        row = levels[site]
        require((row['Territory'],row['Object'],row['Type'])==(area,base,45 if obj else 8) and
                ref['territoryId']==area and ref['levelRow']==todos[base]['levelId']==site and
                all(abs(row[k]-v)<.001 for k,v in zip('XYZ',ref['position'],strict=True)), 'site '+str(site))
        layout = read(f'../npcs/{area}.json')['eobjs' if obj else 'npcs']
        matches = [r for r in layout if r['instanceId']==site]
        if base==2001690:
            require(not matches and row['Radius']==1.5 and row['Yaw']==0, 'review Gridania layout')
            ref.update(yaw=row['Yaw'],evidence='TC Level 4106969 and ToDo only, no matching layout. Click OPEN.')
        else:
            node, = matches
            require(node['eobjBaseId' if obj else 'enpcBaseId']==base and
                    all(abs(row[k]-v)<.001 for k,v in zip('XYZ',node['position'],strict=True)), 'layout')
            if obj:
                ref.update(yaw=node['yaw'],layoutInstanceId=site,layer=node['layer'])
        if base==1001029:
            listener, = [r for r in doc['noScene'] if r['sequence']==seq and r['actor']['id']==base]
            it = dict(sequence=seq,actor=listener['actor'],stepType=step['type'],trigger='talk',
                      completesStep=True,nextSequenceOnComplete=255,tradeItems=[],handsOverItems=False,
                      startsQuestBattle=None,needsFadeOrZoneMove=False)
            rule['playPlan'][1]['when'] = dict(returnIndex=0,op='==',value=1,meaning='YesNo confirmed')
        else:
            it, = [r for r in doc['interactions'] if r['sequence']==seq and r['actor']['id']==base]
        require(defs[it['actor']['define']]['value']==base and it['trigger']==rule['trigger'] and
                it['completesStep'], 'actor')
        if seq==2:
            basis = rule.pop('e27Basis')
            if obj:
                require([x['scene'] for x in rule['playPlan']]==[chain[0]-1,chain[0]], 'wait pair')
                rule.update(headScene=chain[0],playPlan=[dict(scene=chain[0],playAfter=None,when=None)])
            rule['confidence'] = 'inferred-objective'
            it.update(basis=[basis['branch'],'speech cutscene identity, empty lead-in omitted if present'],
                      confidence=rule['confidence'],label='INFERRED timing, live OPEN',alignCost=None)
        require(rule['headScene']==chain[0] and [x['scene'] for x in rule['playPlan']]==chain, 'playback order')
        for n in chain:
            part = parts[n]
            part['cutscenes'] = [c for c in part['cutscenes'] if c['define']!='CUT_SKIP_ENABLE']
            step['scenes'].append({k:part[k] for k in ('scene','offer','accepted','reward','completed')})
        require([c['id'] for n in chain for c in parts[n]['cutscenes']]==cuts==
                [v for n in chain for s in scenes[n] for v in s.get('cutsceneIds',[])], 'cutscene order')
        it.update(headScene=chain[0],scenes=[parts[n] for n in chain],playPlan=rule['playPlan'],hasCutscene=bool(cuts))
        it['placement'] = rule['placement'] = dict(territoryId=area,levelRow=site)
        selected.append(it)
    require(sum(len(s['interactions']) for s in q['steps'])==len(selected), 'only six objective routes')
    used = {s['scene'] for it in selected for s in it['scenes']}
    doc.update(interactions=selected,noScene=[],unusedScenes=[dict(scene=n,role='outside trial') for n in sorted(scenes.keys()-used)],
               alignCost=None,override='66047 trial only. Scene 34 has no confirmed trigger.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True,stepsWithoutMapping=[],stepsWithOrderDpOnly=[])
    return [('trial/66047.json',q),('trial/scenes/66047.json',doc)]


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    check = parser.parse_args().check
    for name,obj in build():
        path = QUESTS/name
        text = json.dumps(obj,ensure_ascii=False,indent=1)+'\n'
        if check:
            require(path.read_text(encoding='utf-8')==text,'stale '+name)
        else:
            path.write_bytes(text.encode())
    print('PASS 66047: 6 sites, 3 independent speech flags, 7/9/10+11, report 33. Scene 34 OPEN.')
