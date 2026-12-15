"""Rebuild the isolated, opt-in QB38 record from local project exports only."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).with_name('instance-qb38.json')
QB = 'data/original-client/quest-battles/'
SOURCES = [QB+'e27-2/qb-38.json', QB+'38.json', QB+'blk-qb-enemies/enemy-bindings.json',
           'data/original-client/catalogue/duties.json',
           'data/story/msq/quests/66087.json', 'data/story/scenes/66087.json']


def require(ok, reason):
    if not ok:
        raise ValueError('QB38: '+reason)


def build():
    lane, raw, overlay, duties, quest, lua = (json.loads((ROOT/p).read_text(encoding='utf-8')) for p in SOURCES)
    t, c, sh = lane['territory'], lane['enterInstance'], lane['sheet']
    duty, = [x for x in duties['duties'] if x['id']==336]
    require((lane['questBattleId'], raw['questBattleId'], sh['quest'], raw['quest']['id'],
             quest['id'], lua['questId'], quest['requirements']['classJobLevel'])==
            (38,38,66087,66087,66087,66087,14), 'quest')
    require((t['cfc'],t['cfcContent'],t['cfcContentLinkType'],t['cfcContentMemberType'],
             t['cfcShortCode'],t['cfcTerritoryType'],t['cfcClassJobLevelSync'])==(336,38,5,1,'e0042',271,18),'CFC')
    require((duty['territoryType'], duty['shortCode'], duty['levelSync'], duty['members']['totalPlayers'])==
            (271,'e0042',18,1), 'duty catalogue')
    require(t['territoryTypeId']==c['territory']==271 and t['name']=='e0042' and c['cfc']==336 and
            (t['bg'],141)==(raw['territory']['survey']['bg'],raw['territory']['survey']['servedTerritoryId']), 'host')
    require((sh['timeLimit'], sh['questBattleScene'], sh['levelSync'])==(30,1,18), 'sync')
    start = c['start']
    require(start['levelRow']==4087657 and start['position']==[258.225,-19.438,-129.719] and start['yaw']==1.2876, 'PopRange')
    seq = {s['seq']:s['listeners'] for s in quest['objectives']['sequences']}
    actor, = [a for a in seq[2] if a['role']=='target']
    point, = quest['objectives']['todos'][1]['levelDetails']
    require((actor['id'],point['object'],point['levelId'],point['territoryId'])==(2001427,2001427,3978247,141) and
            point['sceneMarker']['instanceId']==3978247 and seq[3][0]['id']==5020000 and
            [a['id'] for a in seq[255] if a['role']=='target']==[1004003] and
            raw['resultSequence']==3 and raw['dutyListenerRows'][0]['listener']==5020000, 'listener')
    require(lua['defines']['QUESTBATTLE0']['value']==38 and lua['defines']['EOBJECT0']['value']==actor['id'] and
            [s['scene'] for s in lua['scenes'] if any(i['method']=='YesNoQuestBattle' and
             i['args']==[{'define':'QUESTBATTLE0'}] for i in s['steps'])]==[8], 'prompt')
    gates = lua['hooks']['IsAcceptEvent']['steps']
    require([i['args'] for i in gates[3:5]]==[[False],[True]] and
            all('SEQ_2' in i['condition'] and 'EOBJECT0' in i['condition'] for i in gates[3:5]) and
            '1 <= p1:GetQuestUI8AL' in gates[3]['condition'], 'wait gate')
    objectives = [(r['key'], r['text']) for r in quest['text']['other'] if r['key'].startswith('QIB_TODO')]
    require(objectives==[('QIB_TODO001','打倒加里巴爾德一夥！'),('QIB_TODO002','打倒假面魔道士一夥！')], 'phase order')
    rows = {(x['role'],x['param']):x for x in overlay['rows'] if x['questBattleId']==38}

    def placement(e,role):
        p, level, base = e['param'], e['levelRow'], e['bnpcBaseId']
        pos = e['placement']
        r = rows[role,p]
        layout = raw['enemies' if role=='enemy' else 'allies']['layout']
        source, = [x for x in layout if x['levelRow']==level and x['param']==p]
        require(r['levelRow']==level and r['bnpcBaseId']==base==source['bnpcBaseId']==pos['levelObject'] and
                r['levelTerritory']==pos['levelTerritory']==source['territoryTypeId']==271 and
                r['position']==pos['position']==source['position'] and pos['levelType']==source['levelType']==9 and
                abs(pos['yaw']-source['yaw'])<.001, 'placement '+p)
        return r, dict(param=p,levelRow=level,bnpcBaseId=base,position=pos['position'],yaw=pos['yaw'])

    require(len(rows)==39 and len(raw['enemies']['layout'])==34 and len(raw['allies']['layout'])==5,'layout census')
    enemies, allies, excluded = [], [], []
    waves = [[] for _ in range(5)]
    # Split the thirteen initial attackers by the subgroups of their placement parameters.
    for e in lane['enemies']:
        r, point = placement(e,'enemy')
        p = e['param']
        if p.startswith('INIT_NOTAR_'):
            require(r['status']=='open' and r['helperLike'] and not r['bnpcNameId'],'NOTAR '+p)
            excluded.append(dict(**point, battalion=e['identity']['battalion'],
                reason='Adapted exclusion. OPEN: helper-like, no bound name or targetability evidence.'))
            continue
        require(r['status']=='bound' and r['matchLevel']=='position' and r['nameplateCheck']=='OPEN' and
                r['bnpcNameId']>0 and r['bnpcNameId']==r['observed']['nearestNameId'] and r['name'] and
                not r['helperLike'], 'identity '+p)
        if p=='INIT_POP_1ST_BOSS':
            wave=4
        elif p.startswith('INIT_POP_2ND_'):
            wave=5
        else:
            require(p.startswith('INIT_POP_1ST_') and p.split('_')[-2] in ('01','02','03'), 'subgroup '+p)
            wave=int(p.split('_')[-2])
        waves[wave-1].append(p)
        enemies.append(dict(**point, wave=wave, sourceWave=e['wave'], boss=wave==4, bnpcNameId=r['bnpcNameId'],
            name=r['name'],status='bound',bindingLevel='data',nameplateCheck='OPEN',matchLevel='position',
            evidenceTier=r['evidenceTier'],evidencePaths=r['evidencePaths']+[SOURCES[2]]))
    require(len(excluded)==18 and len(set(x['levelRow'] for x in excluded+enemies))==34 and
            len(set(x['param'] for x in enemies))==16 and list(map(len,waves))==[6,6,1,1,2],'wave coverage')
    require(sum(x['battalion']==0 for x in excluded)==9 and sum(x['battalion']==4 for x in excluded)==9,
            'excluded battalions')
    require([(e['levelRow'],e['bnpcNameId']) for e in enemies if e['wave']>=4]==
            [(4087437,949),(4087572,980),(4087573,617)],'Garibald then masked mage party')
    roles={4087433:('healer',1),4087434:('tank',1),4087459:('damage',1),4087460:('damage',1),4087577:('damage',5)}
    for e in lane['scriptedAllies']:
        r,point=placement(e,'ally')
        role,wave=roles[e['levelRow']]
        require(r['status']=='bound' and r['matchLevel']=='position' and r['bnpcNameId']>0 and r['name'],'ally')
        allies.append(dict(**point,bnpcNameId=r['bnpcNameId'],name=r['name'],wave=wave,role=role,nameplateCheck='OPEN'))
    require([a['levelRow'] for a in allies]==list(roles) and [a['bnpcNameId'] for a in allies]==[935,936,970,970,713]
            and len({a['levelRow'] for a in enemies+allies+excluded})==39,'ally coverage')
    record = dict(questBattleId=38, questId=66087, questName=quest['name'], questLevel=14,
        territoryTypeId=271, territoryName=t['name'], cfc=336,
        cfcCheck=dict(shortCode='e0042',territoryType=271,contentMemberType=1,classJobLevelSync=18),
        hostTerritoryId=141, hostBg=t['bg'], timeLimitMin=30, timeLimitUnit=sh['timeLimitUnit'],
        levelSync=18, questBattleScene=1, start=start,
        promptSeq=2, promptStepType='wait-at-location', promptScene=8, requestKind=10, battleSeq=3, resultSequence=255,
        sequenceBasis='Result listener 5020000 at seq 3, report to 1004003 at 255.',
        promptActors=[dict(kind='eobj', id=2001427, levelRow=3978247,
            source='INFERRED: seq 2 objective and EOBJECT0 gate. Scene 8 proximity to letter trade disputed. Client OPEN.')],
        promptTargets=dict(npcs=[], eobjs=[2001427]), enemies=enemies, sources=SOURCES,
        scriptWaves=waves, scriptAllies=allies, excluded=excluded,
        allyBasis='Position-bound names. Tank, healer and damage roles and arrival waves adapted.',
        waveBasis='Adapted 6/6/1/1/2. QIB_TODO001 Garibald before QIB_TODO002 masked mage. NOTAR excluded by adaptation. Targetability, timing and support OPEN.')
    return dict(schema='original-client-quest-battle-instance/1', generatedBy=Path(__file__).resolve().relative_to(ROOT).as_posix(),
                switch='Offline trial 66087 only. No live registration.', statusRule='Position-bound data, nameplates OPEN. Strict mode refuses data-level names.',
                labels=dict(sheet='TC project exports', candidate='REFERENCE', start='INFERRED', client='OPEN'), battles=[record])


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    text = json.dumps(build(), indent=1, ensure_ascii=False)+'\n'
    if parser.parse_args().check:
        require(OUT.read_text(encoding='utf-8')==text, 'stale binding')
    else:
        OUT.write_text(text, encoding='utf-8', newline='\n')
    trial=build()
    trial['switch']='OF_QUEST_TRIAL includes 66087 and OF_QB38=1. Requires ShadowTrial gates.'
    path=ROOT/QB/'instance-qb38.json'
    content=json.dumps(trial, indent=1, ensure_ascii=False)+'\n'
    if parser.parse_args().check:
        require(path.read_text(encoding='utf-8')==content, 'stale trial binding')
    else:
        path.write_bytes(content.encode())
    print('PASS QB38 CFC 336, PopRange 4087657, 16 enemies, 5 allies, 18 NOTAR excluded, adapted 6/6/1/1/2')
