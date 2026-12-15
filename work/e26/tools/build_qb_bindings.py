"""E27 quest-battle (OF_QUEST_BATTLE=instance, default off): build data/original-client/quest-battles/instance-bindings.json.

The solo instanced quest battle (work/e26/specs/wp-quest-battle.md) needs, per battle, the battle territory, its ContentFinderCondition row,
the time limit, the level sync and the arrival point, and for every enemy placement a BNpcName binding status (AGENTS.md naming rule). This
generator reads them from the INSTALLED TC sheets (read-only, through work/quest-data/common.py) and from project files; nothing is typed here
except the evidence pointers into work/e26/plan/questbattle-enemies.md.

Inputs (read-only):
  TC sheets TerritoryType, QuestBattle, ContentFinderCondition, Level, BNpcName  (D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd)
  data/original-client/quest-battles/<id>.json       enemy layout (Level row, BNpcBase, REF name candidate), entry actor, host field
  data/original-client/quests/definitions-e25d.json  quest steps (prompt step = the step right before the quest-battle step)
  work/e26/plan/questbattle-enemies.md               evidence notes (only referenced by path + section; not parsed)

Output: data/original-client/quest-battles/instance-bindings.json. Status of every enemy row: `bound` needs placement evidence separate from
BNpcBase/ModelChara AND a client nameplate check; no row has either today, so every row is `candidate` (a REFERENCE-tier name candidate whose
TC name was read here) or `open` (no candidate). The instance host refuses a battle with any non-bound enemy unless the labelled test token
`names=candidate` (or `noenemies`) is given (OF_QB_WIRE).

Labels: MEASURED-local = read here from a TC sheet or a project file; REF = reference tier (Sapphire layout via the project files);
INFERRED = reasoning; OPEN = needs the client. Nothing here was seen in the client.

E28 build-2 (qb-entry-ct9003): the enemy rows take the data-level bindings of the blk-qb-enemies lane
(data/original-client/quest-battles/blk-qb-enemies/enemy-bindings.json, keyed by (questBattleId, levelRow, param), role enemy): a row the
lane marks `bound` (TC Level placement + an independent observation of the same base and NameId in that territory + non-empty TC BNpcName
text, the TC name re-read here) becomes `status: bound` with `bindingLevel: data` and `nameplateCheck: OPEN`. Integrator decision, recorded in
docs/original-client-play.md (E28 build-2): the hosts accept a data-level `bound` row (INFERRED until the client nameplate check, live
checklist); OF_QB_BIND=strict restores the earlier gate (a data-level row counts as a candidate only). QB18 (65856) is written `waive: false`
(E27 review S7: its seq 3 has no scene; hand-over-multi is still closed), so neither end waives its capability.

Usage: work/original-client-study/venv/Scripts/python.exe -I -B work/e26/tools/build_qb_bindings.py [--limsa | --gridania | --relic | --guardian] [--check]
"""
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'work', 'quest-data'))
import common as C  # noqa: E402  (sheet reader only; writes nothing)

QB_DIR = os.path.join(ROOT, 'data', 'original-client', 'quest-battles')
OUT = os.path.join(QB_DIR, 'instance-bindings.json')
DEFS = os.path.join(ROOT, 'data', 'original-client', 'quests', 'definitions-e25d.json')
PLAN = 'work/e26/plan/questbattle-enemies.md'
SPEC = 'work/e26/specs/wp-quest-battle.md'
BATTLES = (37, 18, 15, 29)        # spec order: QB37 first
# evidence pointers (section headings of the plan file; MEASURED text hits are quoted there, not here)
PLAN_SECTION = {37: '### QB37 - 66086', 18: '### QB18 - 65856', 15: '### QB15 - 65665', 29: '### QB29 - 66005'}
# prompt actor candidates besides the project entry actor (spec section 3.1: Codex live-support STATUS / R10 route = clue tier)
PROMPT_CLUES = {37: [('npc', 1003996)], 18: [('npc', 1002955)], 15: [], 29: [('npc', 1002647)]}
OVERLAY = os.path.join(QB_DIR, 'blk-qb-enemies', 'enemy-bindings.json')     # E28 build-2: data-level enemy bindings (lane blk-qb-enemies)
NO_WAIVE = {18: 'E27 review S7: seq 3 of 65856 has no scene mapping and its hand-over-multi step is closed; the capability stays closed'}


def load(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def rel(p):
    return os.path.relpath(p, ROOT).replace('\\', '/')


def build(*, guardian=False, relic=False, gridania=False, limsa=False, captain=False, shadow=False, copper=False, ifrit=False, company=False, sylph=False, laurentius=False, wilred=False):
    if sum((guardian,relic,gridania,limsa,captain,shadow,copper,ifrit,company,sylph,laurentius,wilred)) > 1:
        raise SystemExit('choose one trial')
    selected = (12,) if guardian else (14,) if relic else (11,) if gridania else (58,) if wilred else (13,) if laurentius else (57,) if sylph else (46, 47, 48) if company else (45,) if ifrit else (44,) if copper else (38,) if shadow else (39,) if captain else (35,) if limsa else BATTLES
    tt = C.rd('TerritoryType')
    qbs = C.rd('QuestBattle')
    cfcs = C.rd('ContentFinderCondition')
    names = C.S.read(C.EXD, 'BNpcName', None)
    defs = {q['questId']: q for q in load(DEFS)['quests']}
    files = {qb: load(os.path.join(QB_DIR, '%d.json' % qb)) for qb in selected}
    terr_of = {qb: next(t for t, r in tt.items() if r.get('QuestBattle') == qb) for qb in selected}
    level_ids = set()
    for d in files.values():
        level_ids.update(e['levelRow'] for e in d['enemies']['layout'])
    levels = C.S.read(C.EXD, 'Level', C.SCHEMAS['Level'])     # whole sheet: the PopRange rows of each battle territory are looked up by Territory
    overlay = {(r['questBattleId'], r['levelRow'], r['param']): r for r in load(OVERLAY)['rows'] if r.get('role') == 'enemy'}
    out = []
    for qb in selected:
        section = '### QB12 - 65983' if guardian else '### QB14 - 65697' if relic else '### QB11 - 65981' if gridania else '### QB58 - 66318' if wilred else '### QB13 - 69398' if laurentius else '### QB57 - 66260' if sylph else ('### QB%d - %d' % (qb, {46:66216, 47:66218, 48:66217}[qb])) if company else '### QB45 - 65879' if ifrit else '### QB44 - 66196' if copper else '### QB38 - 66087' if shadow else '### QB39 - 65872' if captain else '### QB35 - 66079' if limsa else PLAN_SECTION[qb]
        d = files[qb]
        t = terr_of[qb]
        trow, qrow = tt[t], qbs[qb]
        cfc = int(trow['ContentFinderCondition'])
        crow = cfcs[cfc]
        quest_id = int(qrow['Quest'])
        if laurentius:
            msq = load(os.path.join(ROOT,'data','story','msq','quests','69398.json'))
            if ((quest_id,msq['id'],d['quest']['id']) != (854246,69398,69398) or
                    [(x['questBattleId'],x['linkedQuest'],x['territoryIds']) for x in msq['content']['questBattles']] != [(13,854246,[232])]):
                raise SystemExit('QB13: shared linked quest changed')
            quest_id = msq['id']
        q = defs[quest_id]
        steps = q['steps']
        if relic:
            folder = os.path.join(ROOT,'data','original-client','quests','e27-gap-order-4')
            trial = load(os.path.join(folder,'65697.json'))
            lua = load(os.path.join(ROOT,'data','story','scenes','65697.json'))
            prompt = battle = trial['steps'][3]
            npc, = prompt['targetEnpc']
            hook, = [a for a in prompt['interactions'] if a['actorId']==1003002]
            if ((quest_id,t,cfc,trial['questId'],npc['enpcBaseId'],npc['levelRow'],npc['territoryId']) !=
                    (65697,227,299,65697,1003002,3857282,148) or
                    [(s['seq'],s['type']) for s in trial['steps']] != [(0,'accept'),(1,'talk'),(2,'talk'),(3,'talk'),(4,'talk'),(5,'deliver-item'),(255,'report')] or
                    levels[3857282]['Object']!=1003002 or lua['defines']['QUESTBATTLE0']['value']!=14 or
                    (hook['headScene'],hook['startsQuestBattle']['questBattleId'])!=(5,14) or
                    [s['scene'] for s in lua['scenes'] if any(a.get('method')=='YesNoQuestBattle' and
                        a['args']==[dict(define='QUESTBATTLE0')] for a in s['steps'])]!=[5]):
                raise SystemExit('QB14: recheck relic stages and prompt')
        elif company:
            expected = {46:(66216,1004886,4126725,4126642,152), 47:(66218,1004887,4126792,4126799,140),
                        48:(66217,1004888,4126875,4126868,135)}[qb]
            prompt = battle = steps[2]
            crew, = prompt['targetEnpc']
            lua = load(os.path.join(ROOT, 'data', 'story', 'scenes', '%d.json' % quest_id))
            if ([(s['seq'], s['type']) for s in steps] != [(0,'accept'),(1,'talk'),(2,'talk'),(255,'report')] or
                    (quest_id, crew['enpcBaseId'], crew['levelRow'], lua['defines']['EVENTRANGE0']['value'],
                     crew['territoryId']) != expected or lua['defines']['ACTOR4']['value'] != crew['enpcBaseId'] or
                    lua['defines']['QUESTBATTLE0']['value'] != qb or
                    [s['scene'] for s in lua['scenes'] if any(a.get('method') == 'YesNoQuestBattle' and
                        a['args'] == [dict(define='QUESTBATTLE0')] for a in s['steps'])] != [5,13 if qb == 47 else 6]):
                raise SystemExit('review company rescue quest %d' % quest_id)
        elif wilred:
            lua = load(os.path.join(ROOT,'data','story','scenes','66318.json'))
            npcs = load(os.path.join(ROOT,'data','original-client','npcs','146.json'))['npcs']
            prompt = battle = steps[3]
            if ((quest_id,t,d['entry']['questSequence'],d['entry']['actor']['id'],d['entry']['promptScene']) != (66318,306,3,1006230,13) or
                    [(s['seq'],s['type']) for s in steps] != [(0,'accept'),(1,'investigate'),(2,'deliver-item'),(3,'talk'),(255,'report')] or
                    [(levels[i]['Object'],levels[i]['Territory'],levels[i]['Type']) for i in (4272326,4272327,4253834)] !=
                    [(2001980,146,45),(2001981,146,45),(1006230,146,8)] or
                    not {(1006225,4253205),(1007616,4322405),(1007617,4322409),(1006230,4253834)}.issubset(
                        {(n['enpcBaseId'],n['instanceId']) for n in npcs}) or
                    [lua['defines'][k]['value'] for k in ('QUESTBATTLE0','ACTOR5','EOBJECT0','EOBJECT1','ITEM0','ITEM1')] !=
                    [58,1006230,2001980,2001981,2000974,2000973] or
                    not any(s['scene']==13 and any(a.get('method')=='YesNoQuestBattle' and
                        a['args']==[dict(define='QUESTBATTLE0')] for a in s['steps']) for s in lua['scenes'])):
                raise SystemExit('QB58: review clues and prompt')
        elif laurentius:
            src = load(os.path.join(ROOT, 'data','original-client','quests','e27-gap-data-6','69398.json'))['definition']
            lua = load(os.path.join(ROOT, 'data','story','scenes','69398.json'))
            npcs = load(os.path.join(ROOT,'data','original-client','npcs','153.json'))['npcs']
            prompt = battle = src['steps'][4]
            if ((quest_id,t,d['entry']['questSequence'],d['entry']['actor']['id']) != (69398,232,3,1006201) or
                    [(s['seq'],s['type']) for s in src['steps']] != [(0,'accept'),(1,'talk'),(2,'kill'),(3,'talk'),(4,'talk'),(255,'report')] or
                    [(a['actorId'],a['headScene'],a['startsQuestBattle']['questBattleId']) for a in prompt['interactions']
                     if a.get('startsQuestBattle')] != [(1006203,8,13)] or
                    [lua['defines'][k]['value'] for k in ('QUESTBATTLE0','ACTOR2','ACTOR3','ENEMY0')] != [13,1006201,1006203,4293402] or
                    not any(s['scene']==8 and any(a.get('method')=='YesNoQuestBattle' and
                        a['args']==[dict(define='QUESTBATTLE0')] for a in s['steps']) for s in lua['scenes']) or
                    not {(1006199,4250806),(1006201,4250811),(1006203,4250774)}.issubset(
                        {(n['enpcBaseId'],n['instanceId']) for n in npcs if n.get('layer')=='QST_GaiUsa308'})):
                raise SystemExit('QB13: review placement and prompt')
        elif sylph:
            source = load(os.path.join(ROOT, 'data', 'original-client', 'quests', 'e27-gap-data-2', '66260.json'))
            lua = load(os.path.join(ROOT, 'data', 'story', 'scenes', '66260.json'))
            clue = source['questBattleEntry']
            steps = source['definition']['steps']
            prompt = battle = steps[3]
            if ((quest_id,t,d['entry']['actor']['id'],d['entry']['promptScene']) != (66260,303,1000580,4) or
                    [(s['seq'],s['type']) for s in steps] != [(0,'accept'),(1,'talk'),(2,'talk'),(3,'talk'),(255,'report')] or
                    (clue['questBattleId'],clue['seq'],clue['actorId'],clue['scene']) != (57,3,1002998,4) or
                    [(n['enpcBaseId'],n['levelRow'],n['territoryId']) for n in prompt['targetEnpc']] != [(1002998,3853930,152)] or
                    int(levels[3853930]['Object']) != 1002998 or int(levels[3853930]['Territory']) != 152 or
                    lua['defines']['QUESTBATTLE0']['value'] != 57 or
                    not any(s['scene']==4 and any(a.get('method')=='YesNoQuestBattle' and
                        a['args']==[dict(define='QUESTBATTLE0')] for a in s['steps']) for s in lua['scenes'])):
                raise SystemExit('QB57: review conflicting entry evidence')
        elif ifrit:
            if (quest_id, t, cfc, d['entry']['promptScene']) != (65879, 275, 339, 8) or [
                    (s['seq'], s['type']) for s in steps] != [(0,'accept'), (1,'talk'), (2,'wait-at-location'),
                    (3,'talk'), (4,'quest-battle'), (5,'talk'), (255,'report')]:
                raise SystemExit('QB45: review split stages')
            prompt = battle = steps[2]
            lua = load(os.path.join(ROOT, 'data', 'story', 'scenes', '65879.json'))
            if ([(x['eobjId'], x['levelRow'], x['territoryId']) for x in prompt['targetEobj']] != [(2001592,4092602,145)] or
                    [(x['cfcId'], x['territoryId']) for x in q['instances']] != [(56,1045)] or
                    [(r['sequence'], r['listener']) for r in d['dutyListenerRows']] != [(4,5010000)] or
                    [lua['defines'][k]['value'] for k in ('QUESTBATTLE0','EOBJECT0','INSTANCEDUNGEON0')] != [45,2001592,20001] or
                    not any(s['scene'] == 8 and any(a.get('method') == 'YesNoQuestBattle' and
                        a['args'] == [dict(define='QUESTBATTLE0')] for a in s['steps']) for s in lua['scenes'])):
                raise SystemExit('QB45: review prompt and duty evidence')
        elif captain:
            # No separate client sequence for QB39. The prompt and battle share seq 1.
            if quest_id != 65872 or [(s['seq'], s['type']) for s in steps] != [(0,'accept'),(1,'talk'),(255,'report')] or (
                    d['entry']['promptScene'], d['entry']['actor']['id']) != (2, 1003816):
                raise SystemExit('QB39: review inline battle')
            prompt = battle = steps[1]
        else:
            bi = next(i for i, s in enumerate(steps) if s['type'] == 'quest-battle' and s.get('questBattleId') == qb)
            prompt, battle = steps[bi - 1], steps[bi]
        pops = sorted(((lid, r) for lid, r in levels.items() if r.get('Territory') == t and r.get('Type') == 40), key=lambda x: x[0])
        if not pops:
            raise SystemExit('QB%d: no PopRange (Level Type 40) row in territory %d' % (qb, t))
        start_id, start = pops[0]
        if gridania:
            from math import dist
            def point(lid):
                return tuple(levels[lid][k] for k in 'XYZ')
            objects = [(s['seq'], o['eobjId'], o['levelRow']) for s in steps for o in s.get('targetEobj', [])]
            lua = load(os.path.join(ROOT, 'data', 'story', 'scenes', '65981.json'))
            if (objects != [(1,2000953,3802075),(3,2001194,4202446)] or
                    any((levels[lid]['Object'],levels[lid]['Territory']) != (eid,148) for _,eid,lid in objects) or
                    any(abs(levels[r['instanceId']]['Yaw']-r['yaw'])>.0001 for r in
                        load(os.path.join(os.path.dirname(DEFS),'station-battle-observations.json'))['swords']) or
                    [lua['defines'][k]['value'] for k in ('EOBJECT0','EOBJECT1','QUESTBATTLE0','ITEM0')] != [2000953,2001194,11,2000229] or
                    [s['scene'] for s in lua['scenes'] if any(a.get('method')=='YesNoQuestBattle' and
                        a['args']==[dict(define='QUESTBATTLE0')] for a in s['steps'])] != [3] or
                    [lid for lid,_ in pops] != [3802252,3854496,3986523] or
                    any([lid for lid,_ in pops if dist(point(lid),point(obj)) < 0.5] != [start_id] for _,_,obj in objects)):
                raise SystemExit('QB11: recheck object phases, prompt or arrival candidates')
        host = d['territory']['survey']
        if host.get('bg') != trow['Bg']:
            raise SystemExit('QB%d: host bg %r differs from TerritoryType.Bg %r' % (qb, host.get('bg'), trow['Bg']))
        entry = d['entry']['actor']
        actors = [dict(kind=entry['listenerKind'], id=int(entry['id']), source='%s entry.actor (%s; confidence %s)' % (
            rel(os.path.join(QB_DIR, '%d.json' % qb)), d['entry'].get('label', ''), d['entry'].get('confidence')))]
        if laurentius:
            actors = [dict(kind='npc',id=1006203,source='INFERRED: seq 4 ACTOR3 placement 4250774. Legacy seq 3 ACTOR2 disputed.')]
        if sylph:
            actors = [dict(kind='npc', id=1002998, source='INFERRED: seq 3 Level 3853930, scene 4 has no speaker. Legacy seq 2 NPC 1000580 disputed.')]
        if shadow:
            if (quest_id, prompt['seq'], prompt['type'], battle['seq'], d['entry']['promptScene']) != (
                    66087, 2, 'wait-at-location', 3, 8) or [(o['eobjId'], o['levelRow']) for o in prompt['targetEobj']] != [(2001427,3978247)]:
                raise SystemExit('QB38: review location')
            actors = [dict(kind='eobj', id=2001427, source='INFERRED: sequence 2 Level 3978247; original proximity mapping disputed')]
        if copper:
            if (quest_id, prompt['seq'], prompt['type'], battle['seq'], d['entry']['promptScene']) != (
                    66196, 4, 'talk', 5, 10) or [(n['enpcBaseId'], n['levelRow'], n['territoryId']) for n in prompt['targetEnpc']] != [(1004621,4088929,130)]:
                raise SystemExit('QB44: review post-duty NPC')
            actors = [dict(kind='npc', id=1004621, source='INFERRED: sequence 4 ACTOR1, IsAnnounce and Level 4088929; scene 9 belongs to the earlier duty guard')]
        if ifrit:
            actors = [dict(kind='eobj', id=2001592, source='INFERRED: SEQ_02 wait location before SEQ_03 captivity. Scene 8 timing OPEN.')]
        if company:
            actors = [dict(kind='npc', id=crew['enpcBaseId'], source='INFERRED: ACTOR4 and EVENTRANGE0 are both announced at sequence 2. Prompt scene order OPEN.')]
        if guardian:
            actors = [dict(kind='npc',id=1000456,source='INFERRED: seq 2 ACTOR3 at Level 3803248, prompt 6 only. Scene 5 is the doorman.')]
        if relic:
            actors = [dict(kind='npc',id=1003002,source='INFERRED: seq 3 Level 3857282, scene 5. Legacy seq 2 NPC 1000471 disputed.')]
        for kind, aid in ([] if guardian or relic or gridania or limsa or captain or shadow or copper or ifrit or company or sylph or laurentius or wilred else PROMPT_CLUES[qb]):
            if not any(a['id'] == aid for a in actors):
                actors.append(dict(kind=kind, id=aid, source='%s section 3.1 (Codex live-support STATUS / R10 route: clue tier)' % SPEC))
        if guardian:
            trialpath = 'data/original-client/quests/e27-gap-cap-2/65983.json'
            trial = load(os.path.join(ROOT,trialpath))
            lua = load(os.path.join(ROOT,'data/story/scenes/65983.json'))
            npc, = [n for n in load(os.path.join(ROOT,'data/original-client/npcs/148.json'))['npcs']
                    if n['instanceId']==3803248 and n['enpcBaseId']==1000456]
            listen = trial['e27']['questListeners']
            if ((quest_id,t,cfc,trial['questId'],prompt['seq'],battle['seq'],start_id)!=(65983,226,298,65983,2,3,3803262)
                    or [lua['defines'][k]['value'] for k in ('ACTOR3','EVENTRANGE0','QUESTBATTLE0')]!=[1000456,3854369,12]
                    or (levels[3803248]['Object'],levels[3803248]['Territory'],levels[3854369]['EventId'])!=(1000456,148,65983)
                    or [listen[i]['Listener'] for i in (2,3,15)]!=[5000000,1000456,5020000]
                    or [listen[i]['ActorSpawnSeq'] for i in (2,3,15)]!=[2,2,3]
                    or npc['spawn']['questIds']!=[65983] or not npc['appearance']['complete']
                    or any(abs(coord-levels[3803248][axis])>.001 for coord,axis in zip(npc['position'],'XYZ',strict=True))
                    or [s['scene'] for s in lua['scenes'] if any(a['method']=='YesNoQuestBattle' and
                        a['args']==[dict(define='QUESTBATTLE0')] for a in s['steps'])]!=[6,7]):
                raise SystemExit('QB12: review guardian prompt and placement')
            prompt = trial['steps'][2]
            hook, = [a for a in prompt['interactions'] if a['actorId']==1000456]
            if [p['scene'] for p in hook['playPlan']]!=[5,6] or hook['startsQuestBattle']['questBattleId']!=12:
                raise SystemExit('QB12: review legacy alignment')
            hook.update(headScene=6,playPlan=[dict(scene=6,playAfter=None,when=None)],confidence='INFERRED')
            # Trial adaptation. Only the instance victory passes the prompt and the battle.
            prompt.update(type='talk',targetEnpc=[dict(enpcBaseId=1000456,name=npc['name'],territoryId=148,
                          levelRow=3803248,position=npc['position'],evidence='client-layout')],targetEobj=[],
                          areaRows=[],interactions=[hook],scenes=[])
            trial['capabilities'].remove('eobj-interact')
            trial['trial']=dict(order='INFERRED',source=trialpath,unverified=['range vs commander','scene 7','scene 20','return'])
        enemies = []
        for e in d['enemies']['layout']:
            lv = levels.get(int(e['levelRow']))
            if lv is None or int(lv['Object']) != int(e.get('bnpcBaseId') or 0) or int(lv['Territory']) != t:
                raise SystemExit('QB%d %s: Level row %s does not match the layout (Object/Territory)' % (qb, e['param'], e['levelRow']))
            nc = e.get('nameCandidate') or {}
            nid = int(nc.get('bnpcNameId') or 0)
            tc_name = (names.get(nid) or {}).get('Column0') if nid else None
            if nid and tc_name != nc.get('displayNameTC'):
                raise SystemExit('QB%d %s: candidate BNpcName %d reads %r in TC, file says %r' % (qb, e['param'], nid, tc_name, nc.get('displayNameTC')))
            alt = []
            for row in qrow_params(qrow):
                if row[0].startswith('BNPC_NAME_') and row[1] != nid:
                    alt.append(dict(bnpcNameId=row[1], name=(names.get(row[1]) or {}).get('Column0'), source='QuestBattle sheet param %s (MEASURED-local); '
                               'INFERRED to be the masked mage talk/name constant, not this enemy (%s top finding 1)' % (row[0], PLAN)))
            row = dict(
                param=e['param'], levelRow=int(e['levelRow']), bnpcBaseId=int(e.get('bnpcBaseId') or 0),
                position=[round(float(lv['X']), 3), round(float(lv['Y']), 3), round(float(lv['Z']), 3)], yaw=round(float(lv['Yaw']), 4),
                wave=e.get('wave'), boss=e.get('wave') == 'boss',
                bnpcNameId=None,
                candidate=dict(bnpcNameId=nid, name=tc_name, tier=nc.get('tier')) if nid else None,
                alternatives=alt,
                evidenceTier='REF candidate (Sapphire 3.3 layout matched by BNpcBase) + MEASURED-local Level row; no placement-name evidence',
                evidencePaths=[rel(os.path.join(QB_DIR, '%d.json' % qb)), '%s "%s"' % (PLAN, section)],
                status='candidate' if nid else 'open')
            ov = overlay.get((qb, int(e['levelRow']), e['param']))
            if ov is not None and ov.get('status') == 'bound':
                bid = int(ov['bnpcNameId'])
                if int(ov.get('bnpcBaseId') or 0) != row['bnpcBaseId']:
                    raise SystemExit('QB%d %s: overlay BNpcBase %s differs from the layout %s' % (qb, e['param'], ov.get('bnpcBaseId'), row['bnpcBaseId']))
                tc_bound = (names.get(bid) or {}).get('Column0')
                if not tc_bound or tc_bound != ov.get('name'):
                    raise SystemExit('QB%d %s: overlay BNpcName %d reads %r in TC, overlay says %r' % (qb, e['param'], bid, tc_bound, ov.get('name')))
                row.update(bnpcNameId=bid, name=tc_bound, status='bound', bindingLevel='data', nameplateCheck='OPEN', matchLevel=ov.get('matchLevel'),
                           evidenceTier=ov.get('evidenceTier'), evidencePaths=row['evidencePaths'] + list(ov.get('evidencePaths') or []) + [rel(OVERLAY)])
            enemies.append(row)
        out.append(dict(
            questBattleId=qb, questId=quest_id, questName=q['name'], questLevel=q['level'],
            territoryTypeId=t, territoryName=trow['Name'], placeName=int(trow['PlaceName']), cfc=cfc,
            cfcCheck=dict(shortCode=crow.get('ShortCode'), territoryType=int(crow['TerritoryType']), contentMemberType=int(crow['ContentMemberType']),
                          classJobLevelSync=int(crow['ClassJobLevelSync'])),
            hostTerritoryId=int(host['servedTerritoryId']), hostBg=trow['Bg'],
            timeLimitMin=int(qrow['TimeLimit']), timeLimitUnit='minutes (INFERRED; bare sheet number)',
            levelSync=int(qrow['LevelSync']), questBattleScene=int(qrow['QuestBattleScene']),
            start=dict(levelRow=start_id, position=[round(float(start['X']), 3), round(float(start['Y']), 3), round(float(start['Z']), 3)],
                       yaw=round(float(start['Yaw']), 4), basis='first PopRange (Level Type 40) row of the battle territory (MEASURED-local); as the '
                       'player start: INFERRED', others=[dict(levelRow=lid, position=[round(float(r['X']), 3), round(float(r['Y']), 3), round(float(r['Z']), 3)])
                                                         for lid, r in pops[1:]]),
            promptSeq=int(prompt['seq']), promptStepType=prompt['type'], battleSeq=int(battle['seq']),
            promptActors=actors,
            promptTargets=dict(npcs=[n['enpcBaseId'] for n in prompt.get('targetEnpc', [])], eobjs=[o['eobjId'] for o in prompt.get('targetEobj', [])]),
            enemies=enemies,
            **(dict(waive=False, waiveReason=NO_WAIVE[qb]) if qb in NO_WAIVE else {}),
            sources=['TC TerritoryType %d, QuestBattle %d, ContentFinderCondition %d, Level, BNpcName (MEASURED-local)' % (t, qb, cfc),
                     rel(os.path.join(QB_DIR, '%d.json' % qb)), rel(DEFS), '%s "%s"' % (PLAN, section), SPEC]))
    if captain:
        b, = out
        source = files[39]
        lua_path = 'data/story/scenes/65872.json'
        lua = load(os.path.join(ROOT, lua_path))
        prompt_scene, = [s for s in lua['scenes'] if s['scene'] == source['entry']['promptScene']]
        if (lua['defines']['QUESTBATTLE0']['value'] != 39 or
                [a['args'] for a in prompt_scene['steps'] if a['method'] == 'YesNoQuestBattle'] != [[dict(define='QUESTBATTLE0')]] or
                (levels[3931797]['Object'], levels[3931797]['Territory']) != (1003816, 140)):
            raise SystemExit('QB39: review single-argument prompt and captain placement')
        waves = source['adaptedProposal']['waves']
        if ([(w['wave'], w['members'], w['trigger']) for w in waves] != [
                (n, ['INIT_POP_%02d' % n], 'battle-start' if n == 1 else 'previous-wave-defeated') for n in range(1, 5)] or
                [e['param'] for e in b['enemies']] != [w['members'][0] for w in waves] or
                any(e['status'] != 'bound' for e in b['enemies']) or
                any(max(abs(x-y) for x,y in zip(e['position'], point['position'], strict=True)) > .001
                    for e,point in zip(b['enemies'], source['enemies']['layout'], strict=True))):
            raise SystemExit('QB39: review four adapted waves and positions')
        ally, = source['allies']['layout']
        observed, = [r for r in load(OVERLAY)['rows'] if r['questBattleId'] == 39 and r['role'] == 'ally']
        level = levels[ally['levelRow']]
        if ((ally['param'], ally['levelRow'], ally['bnpcBaseId'], ally['levelType'], ally['territoryTypeId']) !=
                ('INIT_P_POP_01', 4093947, 953, 9, 273) or
                (level['Object'], level['Territory'], level['Type']) != (953, 273, 9) or
                (observed['param'], observed['levelRow'], observed['bnpcBaseId'], observed['levelTerritory']) !=
                ('INIT_P_POP_01', 4093947, 953, 273) or
                (observed['status'], observed['matchLevel'], observed['bnpcNameId']) != ('bound', 'position', 1378) or
                observed['name'] != names[1378]['Column0'] or observed['position'] != ally['position'] or
                any(abs(level[k]-v) > .001 for k,v in zip('XYZ', ally['position'], strict=True)) or
                abs(level['Yaw']-ally['yaw']) > .001):
            raise SystemExit('QB39: review ally binding')
        member = {k: ally[k] for k in ('param','levelRow','bnpcBaseId','position','yaw')}
        member.update(bnpcNameId=observed['bnpcNameId'], name=observed['name'], wave=1, role='damage',
                      nameplateCheck='OPEN', evidence='INFERRED name from position match. Role and arrival wave adapted.')
        b.update(promptScene=prompt_scene['scene'], requestKind=10, scriptWaves=[w['members'] for w in waves],
                 scriptAllies=[member], waveBasis='Adapted proposal in 39.json. Spawn order and timing not verified live.')
        b['sources'].extend([lua_path, rel(OVERLAY)])
    if guardian:
        b, = out
        background = [e for e in b['enemies'] if e['param'].startswith('INIT_NOTAR_')]
        active = [e for e in b['enemies'] if e['param'].startswith('INIT_POP_')]
        if (len(b['enemies'])!=29 or len(background)!=13 or len(active)!=16 or
                sum(e['param'].startswith('INIT_NOTAR_P_POP_') for e in background)!=5 or
                len({e['levelRow'] for e in b['enemies']})!=29 or
                any(e['status']!='bound' for e in active) or
                sorted(e['bnpcNameId'] for e in active)!=sorted([946]+[193]*5+[194]*5+[947]*2+[945,980,617])):
            raise SystemExit('QB12: recheck target groups and names')
        routepath='data/story/msq/quest-battle-adaptations.json'
        route, = [r for r in load(os.path.join(ROOT,routepath))['battles'] if r['questId']==65983]
        waves=[w['members'] for w in route['waves']]
        if list(map(len,waves))!=[6,6,2,2] or sorted(sum(waves,[]))!=sorted(e['param'] for e in active):
            raise SystemExit('QB12: review adapted packs')
        known={r['levelRow']:r for r in load(OVERLAY)['rows'] if r['questBattleId']==12 and r['role']=='ally'}
        allies=[]
        for ally in route['allies']:
            lid=ally['levelId']
            ov=known[lid]
            lv=levels[lid]
            if (lv['Territory']!=226 or lv['Object']!=ally['bNpcBaseId'] or ov['bnpcBaseId']!=lv['Object']
                    or ov['param']!=ally['param'] or ov['status']!='bound' or names[ov['bnpcNameId']]['Column0']!=ov['name']
                    or ally['role']!='damage' or any(abs(lv[k]-v)>.001 for k,v in zip('XYZ',ally['position'],strict=True))):
                raise SystemExit('QB12: ally mismatch')
            allies.append(dict(param=ally['param'],levelRow=lid,bnpcBaseId=lv['Object'],bnpcNameId=ov['bnpcNameId'],
                               name=ov['name'],position=ally['position'],yaw=ally['yaw'],wave=ally['wave'],role=ally['role'],
                               nameplateCheck='OPEN'))
        if [(a['bnpcNameId'],a['wave']) for a in allies]!=[(948,1),(517,1),(621,1),(622,1),(619,4),(620,4)]:
            raise SystemExit('QB12: check script ally names and phases')
        b.update(promptScene=6,enemies=active,backgroundOpen=background,scriptAllies=allies,scriptWaves=waves)
        b['sources'].append(routepath)
        b['sources'] += [trialpath,'data/story/scenes/65983.json','data/original-client/npcs/148.json']
    for b in out:
        c = b['cfcCheck']
        if c['territoryType'] != b['territoryTypeId'] or c['classJobLevelSync'] != b['levelSync'] or c['contentMemberType'] != 1:
            raise SystemExit('QB%d: CFC cross-check failed %s' % (b['questBattleId'], c))
    return dict(
        schema='original-client-quest-battle-instance/1',
        generatedBy='work/e26/tools/build_qb_bindings.py',
        switch='OF_QUEST_BATTLE=instance (default off); test tokens OF_QB_WIRE names=candidate | noenemies',
        statusRule='bound = placement evidence separate from BNpcBase/ModelChara AND a name check. bindingLevel data (E28 build-2, lane '
                   'blk-qb-enemies): TC Level placement + an independent same-base/NameId observation in the battle territory + TC BNpcName text; '
                   'the client nameplate check is OPEN (nameplateCheck) and OF_QB_BIND=strict refuses such rows. candidate = REF name candidate, '
                   'TC name read here; open = no candidate. A battle with any non-bound enemy is refused without a test token.',
        labels=dict(sheet='MEASURED-local (installed TC sheets, read-only)', candidate='REFERENCE tier', start='INFERRED', client='OPEN'),
        battles=out, **(dict(questTrial=trial) if guardian else {}))


def qrow_params(qrow):
    i = 0
    while 'QuestBattleParams[%d].ScriptInstruction' % i in qrow:
        n, v = qrow['QuestBattleParams[%d].ScriptInstruction' % i], qrow['QuestBattleParams[%d].ScriptValue' % i]
        if n:
            yield n, int(v)
        i += 1


def text(doc):
    return json.dumps(doc, ensure_ascii=False, indent=1) + '\n'


def main():
    gridania = '--gridania' in sys.argv
    limsa = '--limsa' in sys.argv
    target = os.path.join(QB_DIR, 'instance-qb35.json') if limsa else OUT
    captain = '--captain' in sys.argv
    shadow = '--shadow' in sys.argv
    copper = '--copper' in sys.argv
    ifrit = '--ifrit' in sys.argv
    company = '--company' in sys.argv
    doc = build(guardian='--guardian' in sys.argv, relic='--relic' in sys.argv, gridania=gridania, limsa=limsa, captain=captain, shadow=shadow, copper=copper, ifrit=ifrit, company=company, sylph='--sylph' in sys.argv, laurentius='--laurentius' in sys.argv, wilred='--wilred' in sys.argv)
    if '--guardian' in sys.argv:
        target = os.path.join(QB_DIR,'instance-qb12.json')
        b, = doc['battles']
        if b['hostTerritoryId']!=148 or b['levelSync']!=18:
            raise SystemExit('QB12: host or level changed')
        doc['switch']='OF_QB12=1 with instance, prompt, room warp and trial 65983'
    elif '--relic' in sys.argv:
        target = os.path.join(QB_DIR,'instance-qb14.json')
        b, = doc['battles']
        if (b['hostTerritoryId']!=148 or b['start']['levelRow']!=3863609 or
                [(x['levelRow'],x['bnpcNameId'],x['status']) for x in b['enemies']]!=
                [(2319770,185,'bound'),(2319771,186,'bound'),(2319772,186,'bound'),(2319773,186,'bound')]):
            raise SystemExit('QB14: check enemy bindings and arrival')
        b.update(promptScene=5,promptStepType='quest-battle')
        b['sources']+=['data/original-client/quests/e27-gap-order-4/65697.json','data/story/scenes/65697.json']
        doc['switch']='OF_QB14=1 with instance, prompt and trial 65697'
        trial=load(os.path.join(ROOT,b['sources'][-2]))
        trial['steps'][3].update(type='quest-battle',questBattleId=14)
        trial['trial']=dict(order='INFERRED',source=b['sources'][-2],unverified=['prompt NPC','return','trade timing'])
        doc['questTrial']=trial
    elif '--wilred' in sys.argv:
        target = os.path.join(ROOT,'work','codex','takeover3','arr-city-rules','qb58-trial.json')
        doc['switch'] = 'Offline only. No live registration.'
        b, = doc['battles']
        b.update(promptScene=13,waive=False,waiveReason='OPEN: scene 12 names Bertliana, scene 13 has no speaker. Level 4252790 name unresolved.')
        b['sources'] += ['data/story/scenes/66318.json','data/original-client/npcs/146.json']
        enemies=b['enemies']
        if (len(enemies)!=16 or len({e['levelRow'] for e in enemies})!=16 or
                [(e['levelRow'],e['candidate']['bnpcNameId']) for e in enemies if e['status']!='bound']!=[(4252790,249)]):
            raise SystemExit('QB58: review enemy placements')
        for e in enemies:
            if e['status']=='bound' and e['candidate']['bnpcNameId']!=e['bnpcNameId']:
                e['alternatives'].append(dict(**e['candidate'], source='Legacy name differs from placement evidence'))
                e['candidate']=dict(bnpcNameId=e['bnpcNameId'],name=e['name'],tier='data')
    elif '--laurentius' in sys.argv:
        target = os.path.join(ROOT,'work','codex','takeover3','arr-city-rules','qb13-trial.json')
        doc['switch'] = 'Offline only. No live registration.'
        b, = doc['battles']
        b.update(linkedQuest=854246,promptScene=8,waive=False,waiveReason='OPEN: seq 4 ACTOR3 inferred, QB13 shared with legacy quest')
        b['sources'] += ['data/story/msq/quests/69398.json','data/original-client/quests/e27-gap-data-6/69398.json','data/story/scenes/69398.json','data/original-client/npcs/153.json']
        if (len(b['enemies'])!=8 or len({e['levelRow'] for e in b['enemies']})!=8 or
                any(e['status']!='bound' for e in b['enemies'])):
            raise SystemExit('QB13: review enemy placements')
    elif '--sylph' in sys.argv:
        target = os.path.join(ROOT, 'work', 'codex', 'takeover3', 'arr-city-rules', 'qb57-trial.json')
        doc['switch'] = 'Offline only. No live registration.'
        b, = doc['battles']
        b.update(promptScene=4, waive=False, waiveReason='OPEN: scene actor and Level 4261155 name')
        b['sources'] += ['data/original-client/quests/e27-gap-data-2/66260.json','data/story/scenes/66260.json']
        enemies = b['enemies']
        unbound = [e for e in enemies if e['status'] != 'bound']
        if (len({e['levelRow'] for e in enemies}) != len(enemies) or len(enemies)!=11 or
                [(e['levelRow'], e['bnpcBaseId'], e['candidate']['bnpcNameId']) for e in unbound] != [(4261155,1584,68)] or
                [e['bnpcNameId'] for e in enemies if e['bnpcBaseId']==1584 and e['status']=='bound'] != [69]*3 or
                any(e['status']=='bound' and e['bnpcNameId']!=e['candidate']['bnpcNameId'] for e in enemies)):
            raise SystemExit('QB57: review disputed placement')
        e = unbound[0]
        e['alternatives'].append(dict(**e['candidate'], source='Legacy reference, not confirmed'))
        e.update(candidate=dict(bnpcNameId=69,name=next(r['name'] for r in enemies if r['bnpcNameId']==69),tier='INFERRED: three other Base 1584 placements'),
                 evidenceTier='OPEN: 68 vs 69. No local placement-specific name.', nameplateCheck='OPEN')
    elif company:
        target = os.path.join(ROOT, 'work', 'codex', 'takeover3', 'arr-city-rules', 'qb-company-trial.json')
        doc['switch'] = 'Offline only. No live registration.'
        for b in doc['battles']:
            enemies = b['enemies']
            b.update(promptScene=None, promptCandidates=[5,13 if b['questBattleId'] == 47 else 6])
            if (len(enemies) != 9 or len({e['levelRow'] for e in enemies}) != 9 or
                    any(e['status'] != 'bound' for e in enemies)):
                raise SystemExit('review company enemy bindings')
    if ifrit:
        target = os.path.join(ROOT, 'work', 'codex', 'takeover3', 'arr-city-rules', 'qb45-trial.json')
        doc['switch'] = 'Offline only. No live registration.'
        b, = doc['battles']
        b.update(promptScene=8)
        enemies = b['enemies']
        if (b['hostTerritoryId'] != 145 or len(enemies) != 22 or len({e['levelRow'] for e in enemies}) != 22 or
                any(e['status'] != 'bound' for e in enemies) or sum(e['boss'] for e in enemies) != 1):
            raise SystemExit('QB45: review enemy bindings')
    if copper:
        target = os.path.join(QB_DIR, 'instance-qb44.json')
        doc['switch'] = 'OF_QB44=1 with matching duty, instance and prompt switches; entry actor INFERRED'
        b, = doc['battles']
        b.update(promptScene=10)
        if (b['territoryTypeId'], b['hostTerritoryId'], b['cfc'], b['start']['levelRow'], b['levelSync']) != (274,130,338,4094656,21) or [
                (e['levelRow'], e['bnpcBaseId'], e['bnpcNameId'], e['status']) for e in b['enemies']] != [
                (4094987,960,991,'bound'), (4094990,961,989,'bound'), (4094992,962,990,'bound')]:
            raise SystemExit('QB44: review sheet change')
    if shadow:
        target = os.path.join(ROOT, 'work', 'codex', 'takeover3', 'arr-city-rules', 'qb38-open.json')
        doc['switch'] = 'Offline only. No live registration.'
        b, = doc['battles']
        b.update(waive=False, waiveReason='OPEN: unidentified placements and post-win cutscene 196', promptScene=8)
        if (b['territoryTypeId'], b['cfc'], b['start']['levelRow'], len(b['enemies'])) != (271,336,4087657,34) or (
                sum(e['status']=='bound' for e in b['enemies']) != 16 or
                sum(e['status']=='open' and e['param'].startswith('INIT_NOTAR') for e in b['enemies']) != 18):
            raise SystemExit('QB38: review bindings')
    if captain:
        target = os.path.join(QB_DIR, 'instance-qb39.json')
        doc['switch'] = 'OF_QB39=1 with matching instance mode and prompt switches'
        b, = doc['battles']
        if (b['territoryTypeId'], b['cfc'], b['start']['levelRow'], b['levelSync']) != (273,337,4093929,18) or [
                (e['levelRow'], e['bnpcBaseId'], e['bnpcNameId']) for e in b['enemies']] != [
                (4093955,954,1381), (4093957,955,1380), (4093961,956,1277), (4093962,956,1277)]:
            raise SystemExit('QB39: review sheet change')
    if gridania:
        target = os.path.join(QB_DIR, 'instance-qb11.json')
        doc['switch'] = 'OF_QB11=1 with matching instance, object and prompt switches'
        b, = doc['battles']
        if ((b['questId'],b['territoryTypeId'],b['hostTerritoryId'],b['cfc'],b['promptSeq'],b['battleSeq']) != (65981,233,148,296,1,2)
                or [(a['kind'],a['id']) for a in b['promptActors']] != [('eobj',2000953)] or len(b['enemies']) != 13
                or any(e.get('matchLevel') != 'position' or e['status'] != 'bound' for e in b['enemies'])):
            raise SystemExit('QB11: review binding evidence')
        quest, = [q for q in load(DEFS)['quests'] if q['questId']==65981]
        if ([(s['seq'],[r['scene'] for r in s['scenes']]) for s in quest['steps']] !=
                [(0,[0,1]),(1,[3]),(2,[]),(3,[5]),(255,[9,10])] or
                quest['steps'][-1]['interactions'][0]['tradeItems'][0]['eventItemId'] != 2000229):
            raise SystemExit('QB11: recheck post-battle scenes and handover')
        survey = load(os.path.join(os.path.dirname(DEFS), 'station-battle-observations.json'))['swords']
        for step in quest['steps']:
            for obj in step.get('targetEobj', []):
                placement, = [r for r in survey if (r['instanceId'],r['eobjBaseId'])==(obj['levelRow'],obj['eobjId'])]
                if (placement['questUses'] != [dict(questId=65981,seq=step['seq'],role='target')] or
                        any(abs(a-b)>.001 for a,b in zip(placement['position'],obj['position'],strict=True))):
                    raise SystemExit('QB11: recheck phase placement')
                obj.update(position=placement['position'], yaw=placement['yaw'], layer=placement['layer'])
        doc['questTrial'] = dict(quest, trial=dict(order='INFERRED', source=rel(DEFS),
            unverified=['scene 5 after victory', 'entry and return', 'report item']))
        b['start']['basis'] = 'INFERRED: only Type 40 row within 0.5m of both phase objects in the matching host map. Client arrival OPEN.'
    if limsa:
        doc['switch'] = 'OF_QB35=1 with matching instance mode and prompt switches'
        b, = doc['battles']
        if (b['questId'], b['territoryTypeId'], b['cfc'], b['start']['levelRow'], len(b['enemies'])) != (66079, 252, 332, 4083620, 7):
            raise SystemExit('QB35: review sheet change')
    t = text(doc)
    if '--check' in sys.argv:
        try:
            with open(target, encoding='utf-8') as f:
                same = f.read() == t
        except OSError:
            same = False
        print(os.path.basename(target) + ' %s' % ('up to date' if same else 'DIFFERS'))
        return 0 if same else 1
    with open(target, 'w', encoding='utf-8', newline='\n') as f:
        f.write(t)
    print('wrote %s' % rel(target))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
