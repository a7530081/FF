#!/usr/bin/env python3
"""E27 lane job-WHM: derive per-quest inventory files for the WHM (白魔道士) job quest chain Lv30-50 from the
existing local data (DATA ONLY; nothing here was run in the client or server).

usage (repo root as cwd): python -I -B -X utf8 tools/e27-job-WHM/build_whm_quests.py [OUT_ROOT]
Reads data/original-client/quests/{class-CNJ-WHM,definitions-e25d,coverage-arr-e25d,kill-bindings-e25d}.json,
data/original-client/quest-battles/<id>.json, data/original-client/progression/CNJ.json.
Writes OUT_ROOT/data/original-client/quests/e27-job-WHM/<questId>.json + register.json + inventory.json (default OUT_ROOT = cwd).
Output is deterministic; check_whm_quests.py re-derives and compares.
"""
import json, os, sys

Q = 'data/original-client/quests/'
AUTHORED = [65977, 66615, 66616, 66617, 66618, 66619, 66620]   # WHM job-quest chain Lv30-50 (66615 = CNJ->WHM unlock quest)
INVENTORY_ONLY = {                                              # listed in inventory.json / STATUS.md, no definition file
    65629: 'CNJ class chain Lv20 (lane class-CNJ-WHM; prerequisite of 65976)',
    65976: 'CNJ class chain Lv25 (lane class-CNJ-WHM; prerequisite of 65977)',
    66049: 'MSQ 青葉的思考 Lv20 (MSQ lane; second prerequisite of 66615)',
    66660: 'relic 復甦的上古武器（酒神杖） Lv50 (relic chain; also needs 66241 and instance-entry)',
    67255: '不淨之物 Lv50 (follows 66620, also needs 65964; story follow-up, not part of the job chain itself)',
}
def served_caps(root):
    """Served set = ClientQuests.cs FrontServedCapabilities AND event_flow.py SUPPORTED_CAPABILITIES, read from the files (no snapshot)."""
    import re
    cs = open(os.path.join(root, "src/Reimagined.Runs/ClientQuests.cs"), encoding="utf8").read()
    m = re.search(r"FrontServedCapabilities\s*=\s*new HashSet<string>\([^)]*\)\s*\{([^}]*)\}", cs)
    py = open(os.path.join(root, "work/original-client-run/event_flow.py"), encoding="utf8").read()
    m2 = re.search(r"^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}", py, re.M)
    if not m or not m2: raise SystemExit("served capability declaration not found (ClientQuests.cs / event_flow.py)")
    rules = set(re.findall(r'"([^"]+)"', m.group(1)))
    front = set(re.findall(r"'([^']+)'", m2.group(1)))
    if rules != front:
        raise ValueError("Front and rules capability sets differ")
    return rules

SERVED = served_caps(".")

EXTRA = {
    66049: ['its prerequisites 66219/66220/66221 are data-ready:cutscene but reach 66216-66218 (前行之路, quest-battle) - coverage-arr-e25d reachableNewCharacter false'],
    66660: ['needs 66241 (傳說中的武器工匠) and instance-entry/eobj-interact/hand-over; scene map order-dp only (coverage)'],
    67255: ['also needs 65964 (希望的燈火, cutscene, listed-held) and event-enemies kill (BNpcBase 4683 -> 披甲戰士 4080, Garland T3 INFERRED); coverage: kill K2 OPEN, order-dp only'],
    65977: ['prerequisites 65629 (CNJ Lv20, event-enemies) and 65976 (CNJ Lv25, quest-battle 56) remain held by class-CNJ',
            'kill name 污濁的土元精 (BNpcName 134) is Garland T3 INFERRED (IC-E25D-KILL-1), not a TC-sheet placement binding',
            'quest battle 17 (territory 235): enemies/allies are REFERENCE tier; win/lose is 改編',
            'reward action 135 中療傷 is client-gated; the packet that sets the quest-completed flag is UNKNOWN (progression CNJ clientGates.questGatedNote)'],
    66615: ['prerequisite 66049 青葉的思考 (cutscene only) is itself unreachable: its prerequisites 66219/66220/66221 need 66216-66218 (quest-battle) per coverage-arr-e25d',
            'quest battle 75 (territory 319) needs an instance binding; scene mapping order-dp only',
            'grants the WHM job (jobQuest.unlocksJob WHM) and 白魔道士之證 (otherReward 15, soul crystal item 4547): client confirmation of the job change remains OPEN',
            'issuer 1000692 @133 differs from receiver 1006751 @153 (turn-in in another territory)'],
    66616: ['kill 慍怒元精 (BNpcBase 1937 -> BNpcName 2043) is Garland T3 INFERRED',
            'todo text carries an unresolved 〔…〕 BNpcName macro', 'event-enemies is not served'],
    66617: ['seq 2 enemy group has BNpcBase 1938 (no name binding) and 1939 (-> 2045, Garland T3 INFERRED): 1938 stays unnamed (OPEN)',
            'scene mapping order-dp only (coverage)'],
    66618: ['eobj-interact (墓碑 x3 with emote 祈禱) is not served; the deliver-item step mixes with it; scenes mapped by order alone (order-dp)',
            'todo texts carry unresolved 〔…〕 macros'],
    66619: ['kill 紅腹盜墓蜂兵 (BNpcBase 1940/1941/1942 -> BNpcName 2046/2047/2048) is Garland T3 INFERRED',
            'event-enemies is not served; scene mapping order-dp only'],
    66620: ['quest battle 76 (territory 320, levelSync 50) needs an instance binding; eobj-interact for the first step is not served',
            'action 140 天賜祝福 is client-gated (flag packet UNKNOWN); reward 白宗裝備箱（品級90） is an item row, box contents not inventoried'],
}


def load(p):
    with open(p, encoding='utf8') as f:
        return json.load(f)


def dump(path, obj):
    with open(path, 'w', encoding='utf8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write('\n')


def derive():
    """Return {file name: object} for all outputs."""
    cls = {q['questId']: q for q in load(Q + 'class-CNJ-WHM.json')['quests']}
    defs = {q['questId']: q for q in load(Q + 'definitions-e25d.json')['quests']}
    cov = {q['questId']: q for q in load(Q + 'coverage-arr-e25d.json')['quests']}
    kb = load(Q + 'kill-bindings-e25d.json')['bindings']
    gated = {g['unlockLink']: g for g in load('data/original-client/progression/CNJ.json')['clientGates']['questGated']}
    bound = {b['questId'] for b in load('data/original-client/quest-battles/instance-bindings.json')['battles']}
    inv, files = [], {}
    for qid in AUTHORED + list(INVENTORY_ONLY):
        c, cv, d = cls.get(qid), cov[qid], defs.get(qid)
        if c is None:   # msq quest: minimal row from definitions-e25d (not in the class file)
            r = d['requirements']
            inv.append({'questId': qid, 'name': d['name'], 'level': d['level'], 'chainRole': 'external', 'inventoryOnlyReason': INVENTORY_ONLY[qid],
                        'requirements': {'previous': [{'id': i} for i in r['previous']], 'previousJoin': r['previousJoin']},
                        'issuer': {'id': d['issuer']['enpcBaseId'], 'name': d['issuer']['name'], 'territoryId': d['issuer']['territoryId']},
                        'receiver': {'id': d['receiver']['enpcBaseId'], 'name': d['receiver']['name'], 'territoryId': d['receiver']['territoryId']},
                        'steps': [{'type': s['type']} for s in d['steps']], 'questBattles': [], 'rewards': {'action': None, 'otherReward': None},
                        'capabilities': cv['capabilities'], 'laneBlockers': list(cv['blockedBy']) + EXTRA.get(qid, [])})
            continue
        rw = c['rewards']
        qbs = []
        for qb in c['questBattles']:
            f = load('data/original-client/quest-battles/%d.json' % qb['questBattleId'])
            if f['quest']['id'] != qid or qid in bound:
                raise ValueError(f"QB{qb['questBattleId']}: review changed ownership or instance binding")
            qbs.append({
                'questBattleId': qb['questBattleId'], 'territoryIds': f['territory']['territoryTypeIds'],
                'levelSync': f['sheet']['levelSync'], 'timeLimitSheet': f['sheet']['timeLimit'], 'label': 'client-sheet',
                'entry': {'headScene': f['entry']['headScene'], 'promptScene': f['entry']['promptScene'], 'scenes': f['entry']['scenes'], 'actorId': f['entry']['actor']['id'], 'actorName': f['entry']['actor']['name'],
                          'confidence': f['entry']['confidence'], 'basis': f['entry']['basis']},
                'alliesReference': [[a['param'], a['nameCandidate']['displayNameTC'], a['nameCandidate']['bnpcNameId']] for a in f['allies']['layout'] if a.get('nameCandidate')],
                'enemiesReference': [[e['param'], e['nameCandidate']['displayNameTC'], e['nameCandidate']['bnpcNameId'], e.get('wave')] for e in f['enemies']['layout'] if e.get('nameCandidate')],
                'referenceTier': 'REFERENCE only (SapphireServer legacy layout, BNpcName read by id from the TC sheet); not placement evidence',
                'winLose': '改編 (adapted; no source)',
            })
        steps = []
        for s in c['steps']:
            steps.append({
                'seq': s['seq'], 'type': s['type'],
                'actors': [{'role': a.get('role'), 'id': a.get('id'), 'name': a.get('name'), 'territoryId': a.get('territoryId')} for a in s.get('actors', [])],
                'todos': [{'text': t['text'], 'textHasBNpcNameMacro': t.get('textHasBNpcNameMacro'), 'qty': t.get('qty'),
                           'areaLevelRows': t.get('areaLevelRows')} for t in s.get('todos', [])],
                'killBindings': [{k: b[k] for k in ('bnpcBaseId', 'layoutLevelRow', 'bnpcNameId', 'name', 'territories', 'tier', 'label')}
                                 for b in kb if b['questId'] == qid and b['seq'] == s['seq']],
                'journalText': (s.get('journalText') or {}).get('text'),
                'journalMapping': (s.get('journalText') or {}).get('mappingLabel'),
            })
        blockers = list(cv.get('blockedBy') or [])
        blockers += ['capability %s is not in FrontServedCapabilities' % cap for cap in cv['capabilities'] if cap not in SERVED]
        blockers += EXTRA.get(qid, [])
        for qb in qbs:
            blockers.append(f"QB{qb['questBattleId']}: absent from instance-bindings.json even with OF_QB_PROMPT=1, OF_QUEST_BATTLE=instance and OF_DUTY=1. Fight and completion OPEN.")
        if qid in (65977, 66615):
            cnj = load(Q + 'e27-class-CNJ/%d.json' % qid)
            if cnj['requirements']['previous'] != [x['id'] for x in c['requirements']['previousQuests']] or [s['seq'] for s in cnj['steps']] != [s['seq'] for s in steps if s['seq'] is not None]:
                raise ValueError(f"{qid}: class-CNJ sequence or prerequisites differ")
            blockers.append('Shared with class-CNJ. The null-sequence quest-battle row is descriptive only. Count this quest once and keep the original numbered sequences.')
        rec = {
            'schema': 'e27-job-whm-quest/1',
            'enabled': False, 'registered': False, 'live': False,
            'status': 'DATA ONLY. Derived from local sheets and decoded scripts; nothing here was run in the client or the server.',
            'questId': qid, 'name': c['name'], 'nativeId': c['nativeId'], 'level': c['level'], 'genre': c['genre'],
            'journalCategory': c['journalCategory'], 'placeName': c['placeName'],
            'chainRole': 'WHM job-quest chain Lv30-50' if qid in AUTHORED else 'external prerequisite or out-of-chain',
            'requirements': {
                'classJobRequiredId': c['requirements']['classJobRequiredId'], 'classJobCategory': c['requirements']['classJobCategory'],
                'previous': [{'id': p['id'], 'name': p['name']} for p in c['requirements']['previousQuests']],
                'previousJoin': c['requirements']['previousQuestJoin'], 'label': 'client-sheet'},
            'issuer': {k: c['issuer'].get(k) for k in ('id', 'name', 'title', 'territoryId', 'territoryName', 'levelId', 'position')} if c['issuer'] else None,
            'receiver': {k: c['receiver'].get(k) for k in ('id', 'name', 'title', 'territoryId', 'territoryName', 'levelId', 'position')} if c['receiver'] else None,
            'actorLabel': 'client-sheet',
            'steps': steps,
            'rewards': {
                'gil': rw['gil'], 'expFactor': rw['expFactor'], 'expAmount': None,
                'expAmountNote': 'only ExpFactor is a sheet value; the amount needs ParamGrow (OPEN)',
                'items': [{'itemId': i['itemId'], 'name': i['name'], 'count': i['count']} for i in rw['items']],
                'optionalItems': [{'itemId': i['itemId'], 'name': i['name'], 'count': i['count']} for i in rw['optionalItems']],
                'action': rw['action'], 'otherReward': rw['otherReward'], 'unlocks': rw['unlocks'], 'label': 'client-sheet'},
            'unlockParams': c['unlockParams'],
            'jobQuest': [j for j in c['jobQuest'] if j['abbr'] == 'WHM'],
            'progressionGate': gated.get(qid),
            'questBattles': qbs,
            'capabilities': cv['capabilities'],
            'coverageStatus': cv['status'], 'coverageBlockedBy': cv['blockedBy'],
            'definitionRef': {'file': Q + 'definitions-e25d.json', 'questId': qid, 'present': d is not None,
                              'gates': d.get('gates') if d else None,
                              'sceneMapFile': (Q + d['sceneMapFile']) if d and d.get('sceneMapFile') else None},
            'completeness': c['completeness'],
            'laneBlockers': list(dict.fromkeys(blockers)),
            'registerEligible': False,
        }
        if qid in INVENTORY_ONLY:
            rec['inventoryOnlyReason'] = INVENTORY_ONLY[qid]
        else:
            files['%d.json' % qid] = rec
        inv.append(rec)
    auth = [r for r in inv if r['questId'] in AUTHORED]
    files['register.json'] = {
        'schema': 'e27-lane-register/1', 'lane': 'job-WHM', 'enabled': False,
        'note': 'quest ids whose every capability is in FrontServedCapabilities, whose prerequisites are reachable the same way and that have no lane blocker. '
                'Empty means: nothing is safe to register.',
        'quests': [r['questId'] for r in auth if set(r['capabilities']) <= SERVED and not r['laneBlockers']],
        'held': {str(r['questId']): r['laneBlockers'] for r in auth},
    }
    files['inventory.json'] = {'schema': 'e27-job-whm-inventory/1', 'servedCapabilities': sorted(SERVED), 'quests': [{
        'questId': r['questId'], 'name': r['name'], 'level': r['level'], 'authored': r['questId'] in AUTHORED,
        'previous': [p['id'] for p in r['requirements']['previous']], 'previousJoin': r['requirements']['previousJoin'],
        'issuer': r['issuer'] and [r['issuer']['id'], r['issuer']['name'], r['issuer']['territoryId']],
        'receiver': r['receiver'] and [r['receiver']['id'], r['receiver']['name'], r['receiver']['territoryId']],
        'stepTypes': [s['type'] for s in r['steps']] + (['quest-battle:' + ','.join(str(b['questBattleId']) for b in r['questBattles'])] if r['questBattles'] else []),
        'actionGranted': r['rewards']['action'], 'otherReward': r['rewards']['otherReward'],
        'capabilities': r['capabilities'], 'laneBlockerCount': len(r['laneBlockers']),
        'inventoryOnlyReason': r.get('inventoryOnlyReason')} for r in inv]}
    return files


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else '.'
    od = os.path.join(out, Q, 'e27-job-WHM')
    os.makedirs(od, exist_ok=True)
    files = derive()
    for name, obj in files.items():
        dump(os.path.join(od, name), obj)
    print('wrote', len(files), 'files to', od, '| register quests:', files['register.json']['quests'])


if __name__ == '__main__':
    main()
