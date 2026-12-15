"""Rebuild the isolated, opt-in QB36 record from local project exports only."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / 'data/original-client/quest-battles/instance-qb36.json'
QB = 'data/original-client/quest-battles/'
SOURCES = [QB+'e27-2/qb-36.json', QB+'36.json', QB+'blk-qb-enemies/enemy-bindings.json',
           'data/original-client/catalogue/duties.json',
           'data/story/msq/quests/66080.json', 'data/story/scenes/66080.json']


def require(ok, reason):
    if not ok:
        raise ValueError('QB36: '+reason)


def build():
    lane, raw, overlay, duties, quest, lua = (json.loads((ROOT/p).read_text(encoding='utf-8')) for p in SOURCES)
    t, c, sh = lane['territory'], lane['enterInstance'], lane['sheet']
    duty, = [x for x in duties['duties'] if x['id']==334]
    require((lane['questBattleId'], raw['questBattleId'], sh['quest'], raw['quest']['id'],
             quest['id'], lua['questId'], quest['requirements']['classJobLevel'])==
            (36,36,66080,66080,66080,66080,14), 'quest')
    require((t['cfc'],t['cfcContent'],t['cfcContentLinkType'],t['cfcContentMemberType'],
             t['cfcShortCode'],t['cfcTerritoryType'],t['cfcClassJobLevelSync'])==(334,36,5,1,'e0040',280,18),'CFC')
    require((duty['territoryType'], duty['shortCode'], duty['levelSync'], duty['members']['totalPlayers'])==
            (280,'e0040',18,1), 'duty catalogue')
    require(t['territoryTypeId']==c['territory']==280 and t['name']=='e0040' and c['cfc']==334 and
            (t['bg'],138)==(raw['territory']['survey']['bg'],raw['territory']['survey']['servedTerritoryId']), 'host')
    require((sh['timeLimit'], sh['questBattleScene'], sh['levelSync'])==(30,1,18), 'sync')
    start = c['start']
    require(start['levelRow']==4102957 and start['position']==[667.682,8.272,524.048] and start['yaw']==-2.74, 'PopRange')
    seq = {s['seq']:s['listeners'] for s in quest['objectives']['sequences']}
    actor, = [a for a in seq[2] if a['role']=='target']
    npc, = quest['objectives']['todos'][1]['levelDetails']
    require((actor['id'],npc['object'],npc['levelId'],npc['territoryId'])==(1003283,1003283,4102420,138) and
            seq[3][0]['id']==5020000 and seq[255][0]['id']==1003282 and 4 not in seq, 'listener')
    require(lua['defines']['QUESTBATTLE0']['value']==36 and lua['defines']['ACTOR2']['value']==actor['id'] and
            [s['scene'] for s in lua['scenes'] if any(i['method']=='YesNoQuestBattle' and
             i['args']==[{'define':'QUESTBATTLE0'}] for i in s['steps'])]==[4] and
            {i['speakerKey'] for s in lua['scenes'] if s['scene']==4 for i in s['steps'] if i['kind']=='talk'}=={'RYSSFLOH'}, 'prompt')
    rows = {(x['role'],x['param']):x for x in overlay['rows'] if x['questBattleId']==36}

    def placement(e,role):
        p, level, base = e['param'], e['levelRow'], e['bnpcBaseId']
        pos = e['placement']
        r = rows[role,p]
        layout = raw['enemies' if role=='enemy' else 'allies']['layout']
        source, = [x for x in layout if x['levelRow']==level and x['param']==p]
        require(r['levelRow']==level and r['bnpcBaseId']==base==source['bnpcBaseId']==pos['levelObject'] and
                r['levelTerritory']==pos['levelTerritory']==source['territoryTypeId']==280 and
                r['position']==pos['position'] and pos['levelType']==9, 'placement '+p)
        return r, dict(param=p,levelRow=level,bnpcBaseId=base,position=pos['position'],yaw=pos['yaw'])

    enemies, allies, excluded = [], [], []
    waves = [[] for _ in range(5)]
    # Split the thirteen initial attackers by the subgroups of their placement parameters.
    for e in lane['enemies']:
        r, point = placement(e,'enemy')
        p = e['param']
        if p.startswith('INIT_NOTAR_'):
            require(r['status']=='open' and r['helperLike'] and not r['bnpcNameId'],'NOTAR '+p)
            excluded.append(dict(param=p,levelRow=e['levelRow'],reason='OPEN: helper-like, no bound name or targetability evidence'))
            continue
        require(r['status']=='bound' and r['matchLevel']=='position' and r['nameplateCheck']=='OPEN' and
                r['bnpcNameId']>0 and r['bnpcNameId']==r['observed']['nearestNameId'] and r['name'] and
                not r['helperLike'], 'identity '+p)
        if p=='INIT_POP_1ST_BOSS':
            wave=5
        elif p.startswith('INIT_POP_2ND_'):
            wave=4
        else:
            require(p.startswith('INIT_POP_1ST_') and p.split('_')[-2] in ('01','02','03'), 'subgroup '+p)
            wave=int(p.split('_')[-2])
        waves[wave-1].append(p)
        enemies.append(dict(**point, wave=wave, sourceWave=e['wave'], boss=wave==5, bnpcNameId=r['bnpcNameId'],
            name=r['name'],status='bound',bindingLevel='data',nameplateCheck='OPEN',matchLevel='position',
            evidenceTier=r['evidenceTier'],evidencePaths=r['evidencePaths']+[SOURCES[2]]))
    require(len(excluded)==10 and len(set(x['levelRow'] for x in excluded+enemies))==26 and
            len(set(x['param'] for x in enemies))==16 and list(map(len,waves))==[6,6,1,2,1],'wave coverage')
    roles={4102995:('tank',1),4102998:('healer',1),4103009:('damage',1),4103010:('damage',1),4103188:('healer',4)}
    for e in lane['scriptedAllies']:
        r,point=placement(e,'ally')
        role,wave=roles[e['levelRow']]
        require(r['status']=='bound' and r['matchLevel']=='position' and r['bnpcNameId']>0 and r['name'],'ally')
        allies.append(dict(**point,bnpcNameId=r['bnpcNameId'],name=r['name'],wave=wave,role=role,nameplateCheck='OPEN'))
    require([a['levelRow'] for a in allies]==list(roles),'ally coverage')
    record = dict(questBattleId=36, questId=66080, questName=quest['name'], questLevel=14,
        territoryTypeId=280, territoryName=t['name'], cfc=334,
        cfcCheck=dict(shortCode='e0040',territoryType=280,contentMemberType=1,classJobLevelSync=18),
        hostTerritoryId=138, hostBg=t['bg'], timeLimitMin=30, timeLimitUnit=sh['timeLimitUnit'],
        levelSync=18, questBattleScene=1, start=start,
        promptSeq=2, promptStepType='talk', promptScene=4, battleSeq=3, resultSequence=255,
        sequenceBasis='Result listener 5020000 at seq 3, report to 1003282 at 255.',
        promptActors=[dict(kind='npc', id=1003283, levelRow=4102420,
            source='INFERRED: seq 2 target and RYSSFLOH in scene 4. Client OPEN.')],
        promptTargets=dict(npcs=[1003283], eobjs=[]), enemies=enemies, sources=SOURCES,
        scriptWaves=waves, scriptAllies=allies, excluded=excluded,
        allyBasis='Position-bound names. Tank, healer and damage roles and arrival waves adapted.',
        waveBasis='Adapted 6/6/1/2/1. NOTAR excluded. Timing, objective, boss order and support OPEN.')
    return dict(schema='original-client-quest-battle-instance/1', generatedBy=Path(__file__).resolve().relative_to(ROOT).as_posix(),
                switch='Trial 66080 only', statusRule='Position-bound data, nameplates OPEN. Strict mode refuses data-level names.',
                labels=dict(sheet='TC project exports', candidate='REFERENCE', start='INFERRED', client='OPEN'), battles=[record])


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    text = json.dumps(build(), indent=1, ensure_ascii=False)+'\n'
    if parser.parse_args().check:
        require(OUT.read_text(encoding='utf-8')==text, 'stale binding')
    else:
        OUT.write_text(text, encoding='utf-8', newline='\n')
    print('PASS QB36 CFC 334, PopRange 4102957, 16 enemies, 5 allies, 10 NOTAR excluded, adapted 6/6/1/2/1')
