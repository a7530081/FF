"""job-DRG lane builder (patch lane). Reads existing repo data read-only, writes ONLY into work/e27/lanes/job-DRG/stage.
Run: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/e27/lanes/job-DRG/build_lane.py
"""
import json, copy, re, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[4]
Q = ROOT / 'data/original-client/quests'
STAGE = pathlib.Path(__file__).resolve().parent / 'stage'
OUT = STAGE / 'data/original-client/quests/e27-job-DRG'
IDS = [65975, 66603, 66604, 66605, 66606, 66607, 66608, 66658, 67225]
OUTSIDE = [65974, 66049, 66241, 65964]
JOBID = {'LNC': 4, 'DRG': 22}

def jl(p):
    return json.load(open(p, encoding='utf8'))

def line_of(rel, needle):
    # 1-based line of the first line containing needle (labels follow the file instead of a hardcoded number)
    for n, l in enumerate((ROOT / rel).read_text(encoding='utf8').splitlines(), 1):
        if needle in l: return n
    raise SystemExit(f'{rel}: {needle!r} not found')

def served_caps():
    src = (ROOT / 'src/Reimagined.Runs/ClientQuests.cs').read_text(encoding='utf8')
    m = re.search(r'FrontServedCapabilities\s*=\s*new HashSet<string>\([^)]*\)\s*\{([^}]*)\}', src)
    cs = sorted(re.findall(r'"([^"]+)"', m.group(1)))
    src2 = (ROOT / 'work/original-client-run/event_flow.py').read_text(encoding='utf8')
    m2 = re.search(r'^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}', src2, re.M)
    py = sorted(re.findall(r"'([^']+)'", m2.group(1)))
    assert cs == py, (cs, py)
    return cs

STEP_CAP = {'kill': 'event-enemies', 'interact-eobj': 'eobj-interact', 'wait-at-location': 'eobj-interact',
            'enter-area': 'eobj-interact', 'quest-battle': 'quest-battle', 'instance-entry': 'instance-duty',
            'deliver-item': 'hand-over'}

def main():
    served = served_caps()
    cs_line = line_of('src/Reimagined.Runs/ClientQuests.cs', 'FrontServedCapabilities = ')
    py_line = line_of('work/original-client-run/event_flow.py', 'SUPPORTED_CAPABILITIES = ')
    cls = {q['questId']: q for q in jl(Q / 'class-LNC-DRG.json')['quests']}
    defs = {q['questId']: q for q in jl(Q / 'definitions-e25d.json')['quests']}
    kb = {(b['questId'], b['seq'], b['bnpcBaseId']): b for b in jl(Q / 'kill-bindings-e25d.json')['bindings']}
    cov = {q['questId']: q for q in jl(Q / 'coverage-arr-e25d.json')['quests']}
    scenes = {i: jl(Q / f'scenes/{i}.json') for i in IDS}
    OUT.mkdir(parents=True, exist_ok=True)
    held = []
    for i in IDS:
        d = copy.deepcopy(defs[i]); c = cls[i]; rq = c['requirements']
        steps = d['steps']
        blockers = []
        seen = set()
        def add(code, detail, label, steps_=None):
            key = (code, detail, tuple(steps_ or []))
            if key in seen: return
            seen.add(key)
            blockers.append({'code': code, 'detail': detail, 'label': label, **({'steps': steps_} if steps_ else {})})
        need = {}
        for s in steps:
            cap = STEP_CAP.get(s['type'])
            if s['type'] == 'kill' and not any(k.get('counter') is None for k in s.get('kills', [])): cap = None   # counted kill = ordinary kill credit
            if cap: need.setdefault(cap, []).append(s['seq'])
            for t in s.get('todos', []):
                if '龍騎士的狀態' in t['text'] or '裝備上' in t['text']:
                    add('job-or-equip-condition', 'ToDo text requires being DRG / having an item equipped: ' + t['text'].replace('\n', ' / '), 'MEASURED definitions-e25d todos[].text (TC); check source not decoded: OPEN', [s['seq']])
        for cap, sq in sorted(need.items()):
            if cap not in served:
                add('capability-not-served', f'capability {cap} is not in FrontServedCapabilities/SUPPORTED_CAPABILITIES; step types need it', f'MEASURED ClientQuests.cs:{cs_line} + definitions-e25d capabilities', sq)
            elif cap == 'hand-over':
                add('hand-over-needs-switch', 'hand-over is served only with OF_QUEST_ALLOW_HANDOVER=1', f'MEASURED event_flow.py:{py_line} comment', sq)
        listed = set(d['capabilities'])
        for cap in sorted(listed - set(served)):
            if cap not in need: add('capability-not-served', f'definitions-e25d lists capability {cap}', 'MEASURED definitions-e25d capabilities', None)
        dp = sorted({s['seq'] for s in steps for it in s.get('interactions', []) if it.get('confidence') == 'order-dp'} )
        if dp: add('scene-map-order-dp', 'step scene mapping is by order alone; measure in the client first', 'MEASURED definitions-e25d gates / INFERRED alignment', dp)
        unmapped = [s['seq'] for s in steps if s['type'] not in ('accept',) and not s.get('interactions')]
        if unmapped: add('step-without-interaction', 'no interaction/scene mapped for the step', 'MEASURED definitions-e25d steps[].interactions empty', unmapped)
        for g in d.get('gates', []):
            add('definitions-gate', g, 'MEASURED definitions-e25d gates')
        unk = []
        for s in steps:
            for e in s.get('targetEobj', []):
                if e.get('evidence') == 'unknown': unk.append({'seq': s['seq'], 'eobjId': e['eobjId'], 'name': e.get('name')})
        if unk: add('eobj-placement-unknown', 'EObj has no Level row/position in the local indices checked (definitions-e25d targetEobj evidence unknown)', 'MEASURED definitions-e25d targetEobj; OPEN', None); blockers[-1]['eobjs'] = unk
        for s in steps:
            for k in s.get('kills', []):
                if k.get('bnpcBaseId') is None: continue
                b = kb.get((i, s['seq'], k['bnpcBaseId']))
                if b: add('enemy-name-inferred', f"BNpcBase {k['bnpcBaseId']} -> BNpcName {b['bnpcNameId']} {b['name']} ({b['tier']}); not a quest-sheet pairing", 'INFERRED kill-bindings-e25d', [s['seq']])
                elif k.get('nameEvidence') in (None, 'INFERRED') or k.get('bnpcNameId') is None:
                    add('enemy-name-inferred', f"BNpcBase {k['bnpcBaseId']} BNpcName {k.get('bnpcNameId')} {k.get('name')} nameEvidence {k.get('nameEvidence')}", 'INFERRED definitions-e25d kills', [s['seq']])
            for t in s.get('targetEnpc', []):
                if t.get('evidence') != 'client-sheet': add('npc-placement-missing', f"ENpc {t.get('enpcBaseId')} {t.get('name')} has no Level row (evidence {t.get('evidence')})", 'MEASURED definitions-e25d targetEnpc', [s['seq']])
        for qb in d.get('questBattles', []):
            add('quest-battle', f"quest battle {qb['questBattleId']}: entry placement unknown; enemy skill schedule, waves, win/lose and timer not in any source (data/original-client/quest-battles/{qb['questBattleId']}.json is Sapphire-reference layout, adapted)", 'MEASURED definitions-e25d questBattles + quest-battles json; OPEN')
        for ins in d.get('instances', []):
            add('instance-duty', f"cfc {ins['cfcId']} {ins['name']} (territory {ins['territoryId']}, Lv{ins['levelRequired']}): the quest step needs the duty cleared as DRG", 'MEASURED definitions-e25d instances')
        sc = scenes[i]
        evi = sc.get('eventItemVars') or []
        if evi:
            ids_ = sorted({it['eventItemId'] for e in evi for it in e.get('items', [])})
            add('event-items-unresolved', f"scene map reports event item ids {ids_} (sequence/var in scenes/{i}.json); their TC names are ToDo macros 〔…〕 not resolved here, grant/consume rules unverified", 'MEASURED scenes/%d.json eventItemVars (client-lua-static); OPEN' % i)
        # requirement / reward detail (class file, client-sheet)
        r = c['rewards']
        e27 = {
            'schema': 'e27-job-drg-quest/1', 'lane': 'job-DRG',
            'switch': 'inert: not in playable.json, not merged by any loader, no OF_* flag read',
            'chain': {'family': 'LNC-DRG', 'kind': 'class' if i == 65975 else ('job-unlock' if i == 66603 else 'job'), 'role': next((m['role'] for m in c['memberships']), None)},
            'requirementsDetail': {
                'previousQuests': rq['previousQuests'], 'previousJoin': rq.get('previousQuestJoin'),
                'classJobCategory': rq['classJobCategory'], 'classJobRequiredId': rq['classJobRequiredId'],
                'classJobRequiredAbbr': {v: k for k, v in JOBID.items()}.get(rq['classJobRequiredId']),
                'classJobCategory1': rq.get('classJobCategory1'), 'acceptChecks': rq['acceptChecks'], 'questLock': rq['questLock'],
                'questLevel': c['level'], 'label': 'client-sheet (class-LNC-DRG.json requirements)'},
            'rewardsDetail': {'expFactor': r.get('expFactor'), 'expAmount': r.get('expAmount'), 'gil': r.get('gil'), 'items': r.get('items', []),
                              'optionalItems': r.get('optionalItems', []), 'action': r.get('action'), 'otherReward': r.get('otherReward'),
                              'unlocks': r.get('unlocks', []), 'label': 'client-sheet (Quest reward columns)'},
            'unlockParams': c.get('unlockParams', []),
            'stepTypes': [s['type'] for s in steps],
            'capabilitiesNeeded': sorted(set(d['capabilities'])),
            'capabilitiesUnserved': sorted(set(d['capabilities']) - set(served)),
            'servedCapabilitiesAtBuild': served,
            'questBattleIds': [q['questBattleId'] for q in d.get('questBattles', [])],
            'instanceCfcIds': [x['cfcId'] for x in d.get('instances', [])],
            'blockers': blockers,
            'coverageStatus': cov[i]['status'],
            'sources': ['data/original-client/quests/class-LNC-DRG.json', 'data/original-client/quests/definitions-e25d.json',
                        'data/original-client/quests/kill-bindings-e25d.json', 'data/original-client/quests/coverage-arr-e25d.json',
                        f'data/original-client/quests/scenes/{i}.json', 'evidence/jobs/quest-locked-actions.json'],
        }
        d['e27'] = e27
        (OUT / f'{i}.json').write_text(json.dumps(d, ensure_ascii=False, indent=1) + '\n', encoding='utf8', newline='\n')
        held.append({'questId': i, 'name': d['name'], 'level': d['level'], 'capabilitiesUnserved': e27['capabilitiesUnserved'],
                     'blockerCodes': sorted({b['code'] for b in blockers}), 'action': r.get('action')})
    outs = []
    for i in OUTSIDE:
        q = defs.get(i)
        outs.append({'questId': i, 'name': q['name'] if q else None, 'level': q['level'] if q else None,
                     'capabilities': q['capabilities'] if q else None, 'inDefinitionsE25d': bool(q),
                     'note': ('OPEN: not in definitions-e25d nor index-quests.json; name 傳說中的武器工匠 taken from the 66658 previousQuests entry in class-LNC-DRG.json' if i == 66241 else None)})
    reg = {'schema': 'e27-lane-register/1', 'lane': 'job-DRG', 'switch': 'none: data only',
           'servedCapabilities': served,
           'register': [],
           'registerNote': 'No DRG Lv30-50 quest needs only served capabilities; every quest has >=1 unserved capability (see held). Nothing to merge into playable.json.',
           'held': held, 'outsideRangePrerequisites': outs}
    (OUT / 'register.json').write_text(json.dumps(reg, ensure_ascii=False, indent=1) + '\n', encoding='utf8', newline='\n')
    print('wrote', len(IDS), 'quests + register; served', served)

main()
