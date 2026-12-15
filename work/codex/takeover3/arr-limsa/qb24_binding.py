"""Rebuild the isolated, opt-in QB24 record from local project exports only."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / 'data/original-client/quest-battles/instance-qb24.json'
QB = 'data/original-client/quest-battles/'
SOURCES = [QB+'e27-1/qb-24.json', QB+'24.json', QB+'blk-qb-enemies/enemy-bindings.json',
           'data/original-client/catalogue/duties.json',
           'data/original-client/quests/e27-gap-data-1/65950.json', 'data/story/scenes/65950.json']


def require(ok, reason):
    if not ok:
        raise ValueError('QB24: '+reason)


def build():
    lane, raw, overlay, duties, quest, lua = (json.loads((ROOT/p).read_text(encoding='utf-8')) for p in SOURCES)
    t, c, sh = lane['territory'], lane['contentFinderCondition'], lane['sheet']
    duty, = [x for x in duties['duties'] if x['id']==313]
    require((lane['questBattleId'], raw['questBattleId'], sh['questLink'], raw['quest']['id'],
             quest['questId'], lua['questId'], quest['level'])==(24,24,65950,65950,65950,65950,14), 'quest')
    require((c['row'], c['content'], c['contentLinkType'], c['contentMemberType'], c['shortCode'],
             c['territoryType'], c['classJobLevelSync'])==(313,24,5,1,'e0018',249,18), 'CFC')
    require((duty['territoryType'], duty['shortCode'], duty['levelSync'], duty['members']['totalPlayers'])==
            (249,'e0018',18,1), 'duty catalogue')
    require((t['territoryTypeId'], t['name'], t['hostFieldCandidates'], t['bg'])==
            (249,'e0018',[135],raw['territory']['survey']['bg']), 'host field')
    require((sh['timeLimit'], sh['questBattleScene'], sh['levelSync'])==(30,1,18), 'sync')
    start, = lane['start']['popRange']
    require(start['levelRow']==lane['start']['chosen']==3970393 and
            start['position']==[164.913,14.096,676.201] and start['yaw']==-2.7266, 'PopRange')
    prompt = quest['steps'][3]
    npc, = prompt['targetEnpc']
    require((prompt['seq'], prompt['type'], npc['enpcBaseId'], npc['levelRow'], npc['territoryId'],
             quest['steps'][4]['seq'])==(3,'talk',1002237,3766655,135,4), 'listener')
    require(lua['defines']['QUESTBATTLE0']['value']==24 and
            [s['scene'] for s in lua['scenes'] if any(i['method']=='YesNoQuestBattle' and
             i['args']==[{'define':'QUESTBATTLE0'}] for i in s['steps'])]==[4], 'prompt')
    waves = [x['members'] for x in raw['adaptedProposal']['waves']]
    require(list(map(len,waves))==[4,5,4], 'adapted waves')
    rows = [x for x in overlay['rows'] if x['questBattleId']==24 and x['role']=='enemy']
    require(len(rows)==len(lane['enemies'])==len(raw['enemies']['layout'])==
            len({e['levelRow'] for e in rows})==len({p for w in waves for p in w})==13, 'enemy count')
    enemies = []
    for e in lane['enemies']:
        p, level, base = e['param'], e['levelRow'], e['bnpcBaseId']
        pos = e['placement']
        r, = [x for x in rows if x['levelRow']==level and x['param']==p]
        source, = [x for x in raw['enemies']['layout'] if x['levelRow']==level and x['param']==p]
        require(r['bnpcBaseId']==base==source['bnpcBaseId']==pos['levelObject'] and
                r['levelTerritory']==pos['territoryTypeId']==source['territoryTypeId']==249 and
                r['position']==pos['position'] and pos['levelType']==9, 'placement '+p)
        require(r['status']=='bound' and r['matchLevel']=='position' and r['nameplateCheck']=='OPEN' and
                r['bnpcNameId']>0 and r['bnpcNameId']==r['observed']['nearestNameId'] and r['name'] and
                not r['helperLike'], 'identity '+p)
        wave = 3 if e['wave']=='group-L' else e['wave']
        require(r['wave']==e['wave']==source['wave'] and p in waves[wave-1], 'wave '+p)
        nc = e['nameCandidate']
        enemies.append(dict(param=p, levelRow=level, bnpcBaseId=base, position=pos['position'], yaw=pos['yaw'],
            wave=wave, sourceWave=e['wave'], boss=False, bnpcNameId=r['bnpcNameId'], name=r['name'], status='bound',
            bindingLevel='data', nameplateCheck='OPEN', matchLevel='position',
            candidate=dict(bnpcNameId=nc['bnpcNameId'], name=nc['nameTC'], tier=nc['tier']), alternatives=[],
            evidenceTier=r['evidenceTier'], evidencePaths=r['evidencePaths']+[SOURCES[2]]))
    allies=[]
    for point, (row,base,name,role) in zip([a for a in raw['allies']['layout'] if a['levelType']==9],
            [(3970427,938,815,'tank'),(3970428,939,816,'healer')],strict=True):
        r, = [v for v in overlay['rows'] if v['questBattleId']==24 and v['role']=='ally' and v['levelRow']==row]
        require((r['bnpcBaseId'],r['bnpcNameId'],r['status'],r['matchLevel'],r['levelTerritory'])==
                (base,name,'bound','position',249) and point['levelRow']==row and point['position']==r['position'], 'ally')
        allies.append(dict(param=r['param'],levelRow=row,bnpcBaseId=base,bnpcNameId=name,name=r['name'],
            position=r['position'],yaw=point['yaw'],wave=1,role=role,nameplateCheck='OPEN'))
    record = dict(questBattleId=24, questId=65950, questName=quest['name'], questLevel=14,
        territoryTypeId=249, territoryName=t['name'], placeName=t['placeNameId'], cfc=313,
        cfcCheck={k:c[k] for k in ('shortCode','territoryType','contentMemberType','classJobLevelSync')},
        hostTerritoryId=135, hostBg=t['bg'], timeLimitMin=30, timeLimitUnit=sh['timeLimitUnit'],
        levelSync=18, questBattleScene=1, start=dict(start, basis=lane['start']['choiceLabel'], others=[]),
        promptSeq=3, promptStepType='talk', promptScene=4, battleSeq=254, resultSequence=4,
        sequenceBasis='Adapted internal stage 254 only. Win resumes at 4. Original battle stage unknown.',
        promptActors=[dict(kind='npc', id=1002237, levelRow=3766655,
            source='INFERRED: seq 3 report NPC. Earlier seq 2 alignment by proximity disputed. Client OPEN.')],
        promptTargets=dict(npcs=[1002237], eobjs=[]), enemies=enemies, sources=SOURCES,
        scriptWaves=waves, scriptAllies=allies, allyBasis='Positions and names data-bound. Tank/healer roles and timing adapted for solo play.',
        waveBasis='Adapted 4/5/4 from 24.json. Original timing, objective and support OPEN.')
    return dict(schema='original-client-quest-battle-instance/1', generatedBy=Path(__file__).resolve().relative_to(ROOT).as_posix(),
                switch='Trial 65950 only', statusRule='Position-bound data, nameplates OPEN. Strict mode refuses data-level names.',
                labels=dict(sheet='TC project exports', candidate='REFERENCE', start='INFERRED', client='OPEN'), battles=[record])


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    text = json.dumps(build(), indent=1, ensure_ascii=False)+'\n'
    if parser.parse_args().check:
        require(OUT.read_text(encoding='utf-8')==text, 'stale binding')
    else:
        OUT.write_text(text, encoding='utf-8', newline='\n')
    print('PASS QB24 CFC 313, PopRange 3970393, 13 position bindings, adapted 4/5/4')
