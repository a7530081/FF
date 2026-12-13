#!/usr/bin/env python3
"""Checker for lane job-WHM (engineering check of DATA ONLY files; says nothing about client behaviour).

usage (repo root as cwd): python -I -B -X utf8 tools/e27-job-WHM/check_whm_quests.py [OUT_ROOT]
OUT_ROOT = directory holding data/original-client/quests/e27-job-WHM (default cwd). Sources are always read from cwd.
Exit 0 = all checks pass.
"""
import importlib.util, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
Q = 'data/original-client/quests/'
fails = []


def check(cond, msg):
    if not cond:
        fails.append(msg)


def load(p):
    with open(p, encoding='utf8') as f:
        return json.load(f)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else '.'
    od = os.path.join(out, Q, 'e27-job-WHM')
    spec = importlib.util.spec_from_file_location('build_whm_quests', os.path.join(HERE, 'build_whm_quests.py'))
    b = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(b)

    # 1. served set parsed from the source, not hard-coded
    src = open('src/Reimagined.Runs/ClientQuests.cs', encoding='utf8').read()
    m = re.search(r'FrontServedCapabilities\s*=\s*new HashSet<string>[^{]*\{([^}]*)\}', src)
    check(m is not None, 'cannot parse FrontServedCapabilities from ClientQuests.cs')
    served = set(re.findall(r'"([^"]+)"', m.group(1))) if m else set()
    check(served == b.SERVED, 'builder SERVED %s != ClientQuests.cs %s (regenerate: served set changed)' % (sorted(b.SERVED), sorted(served)))

    # 2. files are inert and match the sources
    cls = {q['questId']: q for q in load(Q + 'class-CNJ-WHM.json')['quests']}
    gated = {g['unlockLink']: g for g in load('data/original-client/progression/CNJ.json')['clientGates']['questGated']}
    want_action = {65977: (135, '中療傷'), 66615: (136, '神速詠唱'), 66616: (137, '再生'), 66617: (131, '大療傷'), 66619: (139, '神聖'), 66620: (140, '天賜祝福')}
    bound = {qb['questId'] for qb in load('data/original-client/quest-battles/instance-bindings.json')['battles']}
    for qid in b.AUTHORED:
        p = os.path.join(od, '%d.json' % qid)
        check(os.path.exists(p), 'missing %s' % p)
        if not os.path.exists(p):
            continue
        r = load(p)
        c = cls[qid]
        check(r['schema'] == 'e27-job-whm-quest/1', '%d schema' % qid)
        check(r['enabled'] is False and r['registered'] is False and r['live'] is False, '%d not inert' % qid)
        check(r['questId'] == qid and r['name'] == c['name'] and r['level'] == c['level'], '%d id/name/level differ from class-CNJ-WHM.json' % qid)
        check([p_['id'] for p_ in r['requirements']['previous']] == [p_['id'] for p_ in c['requirements']['previousQuests']], '%d prerequisites differ' % qid)
        check(r['requirements']['previousJoin'] == c['requirements']['previousQuestJoin'], '%d previousJoin differs' % qid)
        check(r['requirements']['classJobRequiredId'] in (6, 24), '%d classJobRequiredId %s not CNJ/WHM' % (qid, r['requirements']['classJobRequiredId']))
        act = r['rewards']['action']
        if qid in want_action:
            check(act is not None and (act['id'], act['name']) == want_action[qid], '%d reward action %s != %s' % (qid, act, want_action[qid]))
            check(qid in gated and gated[qid]['actionId'] == want_action[qid][0], '%d progression questGated link missing or different' % qid)
            check(r['progressionGate'] is not None and r['progressionGate']['actionId'] == want_action[qid][0], '%d progressionGate not carried' % qid)
        else:
            check(act is None, '%d unexpected reward action %s' % (qid, act))
        check(r['registerEligible'] is False, '%d registerEligible' % qid)
        check(len(r['laneBlockers']) > 0, '%d has no blocker listed yet is not registered' % qid)
        # labels: no kill binding may claim sheet-level evidence
        for s in r['steps']:
            for k in s['killBindings']:
                check(k['label'] != 'client-sheet', '%d seq %s kill binding claims client-sheet' % (qid, s['seq']))
        if qid in (65977, 66615):
            cnj = load(Q + 'e27-class-CNJ/%d.json' % qid)
            check(cnj['status'] == 'held' and not cnj['registrable'], '%d duplicate CNJ registration' % qid)
            check([s['type'] for s in r['steps'] if s['seq'] is None] == ['quest-battle'], '%d extra sequence' % qid)
        for qb in r['questBattles']:
            bid = qb['questBattleId']
            entry = load('data/original-client/quest-battles/%d.json' % bid)['entry']
            check(all(qb['entry'][key] == entry[key] for key in ('headScene', 'promptScene', 'confidence')), '%d entry mismatch' % qid)
            check(qid not in bound and any(t.startswith('QB%d: absent from instance-bindings.json' % bid) for t in r['laneBlockers']), '%d missing instance blocker' % qid)
            check('REFERENCE' in qb['referenceTier'], '%d quest battle %s lost REFERENCE tier' % (qid, qb['questBattleId']))
            check(os.path.exists('data/original-client/quest-battles/%d.json' % qb['questBattleId']), '%d quest-battle file missing' % qid)
    check(b.AUTHORED == sorted(b.AUTHORED), 'AUTHORED not ascending')
    # job unlock quest
    j = load(os.path.join(od, '66615.json'))
    check(any(x['unlocksJob'] == 'WHM' for x in j['jobQuest']), '66615 does not unlock WHM in jobQuest')
    check(j['rewards']['otherReward'] and j['rewards']['otherReward']['id'] == 15, '66615 otherReward != 白魔道士之證 (15)')

    # 3. register is a subset of the served-only quests
    reg = load(os.path.join(od, 'register.json'))
    check(reg['enabled'] is False, 'register enabled')
    check(not reg['quests'], 'expected empty WHM register')
    for qid in reg['quests']:
        r = load(os.path.join(od, '%d.json' % qid))
        check(set(r['capabilities']) <= served, 'register %d has capability outside the served set' % qid)
        check(not r['laneBlockers'], 'register %d has lane blockers' % qid)
        check(all(p['id'] in reg['quests'] for p in r['requirements']['previous']) or r['requirements']['previousJoin'] == 'any',
              'register %d prerequisite not registered' % qid)
    check(set(map(int, reg['held'])) | set(reg['quests']) >= set(b.AUTHORED), 'register does not account for every authored quest')

    # 4. staleness: re-derive and compare byte-for-byte semantics
    for name, obj in b.derive().items():
        p = os.path.join(od, name)
        check(os.path.exists(p) and load(p) == obj, '%s differs from a fresh derive (stale or edited)' % name)

    print('quests checked: %d, register quests: %s, served: %s' % (len(b.AUTHORED), reg['quests'], sorted(served)))
    if fails:
        print('FAIL (%d):' % len(fails))
        for f in fails:
            print(' -', f)
        return 1
    print('PASS')
    return 0


if __name__ == '__main__':
    sys.exit(main())
