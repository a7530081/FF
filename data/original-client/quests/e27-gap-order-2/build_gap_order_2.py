"""E27 lane gap-order-2: static scene findings for order-dp scene mappings.  Writes only to --out.

Input (read-only): data/original-client/quests/scenes/<id>.json (scene map), data/story/scenes/<id>.json (decoded client Lua),
work/quest-data/cache/records.json (untracked cache: step target lists; they are copied into each output file so the checker
does not need the cache), work/codex/arr-base/quest-status.json (the work list).

Rules.  A pin never changes a head scene: it only raises an order-dp interaction to 'order-exact' when the rule agrees with the
scene the DP already chose.
  SOLE     the script has exactly one scene and the map has exactly one interaction (and no noScene).         MEASURED-static (counts)
  NAMEORD  per actor NAME: events (distinct seq, actor id; no two events share a seq; each event one talk/other scene) and the
           scenes whose non-system speakers all belong to that name are equally many; pair them in seq order.  Applied only when
           every already-confident event of the group agrees.  Speaker key -> name = the decoded script's own `speakers` join or,
           for one unresolved key whose candidate list leaves exactly one name, elimination.  INFERRED; `--validate` reproduces the
           out-of-sample check over all scene maps.
  NOOP     NOT a pin.  Every scene of the interaction is a return-only handler in the decoded script and every unclaimed scene
           strictly between the nearest earlier-seq and later-seq (not 255) confident anchors is return-only as well.  The
           interaction keeps order-dp; the file records `scene immaterial (INFERRED), head OPEN` with the candidate scenes.
"""
import argparse, collections, json, os, re, sys

SYSTEM = re.compile(r'(SYSTEM|POP_MESSAGE|ACCESS_MESSAGE|Q\d+$)')
RANK = {'structure': 4, 'join': 3, 'reference': 2, 'order-exact': 2, 'order-dp': 1, 'none': 0}
NEED = ('accept', 'talk', 'report', 'deliver-item', 'accept-and-complete', 'interact-eobj', 'investigate', 'guild-join-dialogue')
COMPLETING_TYPES = ('talk', 'deliver-item', 'report', 'accept-and-complete', 'interact-eobj', 'investigate')
COMPLETING_ROLES = ('target', 'issuer', 'area-target')
LANE = 'gap-order-2'
HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = 'data/original-client/quests/e27-gap-order-2/build_gap_order_2.py'
# Lanes whose patches already carry a definition record for the quest (checked against work/e27/lanes on 2026-12-12): skipped, noted only.
COVERED = {65607: 'job-BRD', 65855: 'class-MRD, job-WAR', 65974: 'class-LNC', 66090: 'class-PGL (blocker record)', 66591: 'job-PLD',
           66601: 'job-MNK', 66612: 'job-BLM, duty-2', 66621: 'job-BRD', 66655: 'job-WAR', 66661: 'job-BRD', 67207: 'job-SCH'}


def jl(p):
    with open(p, encoding='utf8') as f:
        return json.load(f)


def scene_speakers(script):
    out = {}
    for sc in script['scenes']:
        ks = []
        for st in sc['steps']:
            k = st.get('speakerKey')
            if k and k not in ks and not SYSTEM.match(k):
                ks.append(k)
        out[sc['scene']] = ks
    return out


def is_empty_scene(script, n):
    sc = next(s for s in script['scenes'] if s['scene'] == n)
    return all(st['kind'] in ('return', 'wait') for st in sc['steps'])


def key_names(script):
    sp = script['speakers']
    res = {k: v.get('name') for k, v in sp.items()}
    how = {k: 'sheet' for k, v in res.items() if v}
    named = {n for n in res.values() if n}
    un = [k for k, v in res.items() if not v]
    if un:
        cand = None
        for k in un:
            c = set(sp[k].get('candidates') or [])
            cand = c if cand is None else cand & c
        rest = sorted((cand or set()) - named)
        if len(un) == 1 and len(rest) == 1:
            res[un[0]] = rest[0]
            how[un[0]] = 'elimination'
    return res, how


def pk(i):
    return (i['sequence'], i['actor']['id'], i['headScene'])


def role_map(m):
    roles = {}
    for i in m['interactions']:
        for sc in i['scenes']:
            roles[sc['scene']] = sc['role']
    for u in m['unusedScenes']:
        roles[u['scene']] = u['role']
    return roles


def nameord_groups(m, script):
    """structural groups of the NAMEORD rule: (name, sorted event keys, events, scene list, speaker keys, how); no anchor test here"""
    roles = role_map(m)
    ss = scene_speakers(script)
    kn, how = key_names(script)
    byname = collections.defaultdict(dict)
    for i in m['interactions']:
        a = i['actor']
        if a.get('listenerKind') == 'npc' and a.get('name'):
            byname[a['name']][(i['sequence'], a['id'])] = i
    out = []
    for N, ev in byname.items():
        keys = sorted(ev)
        if len({k[0] for k in keys}) != len(keys):
            continue
        if any(not (len(ev[k]['scenes']) == 1 and ev[k]['scenes'][0]['role'] in ('talk', 'other')) for k in keys):
            continue
        K = {k for k, n in kn.items() if n == N}
        S = sorted(sc for sc, ks in ss.items() if ks and set(ks) <= K and roles.get(sc) in ('talk', 'other'))
        if len(S) != len(keys) or not S:
            continue
        out.append((N, keys, ev, S, K, how))
    return out


def solve(m, script):
    """-> (pins, noops): pins {pk: {rule, detail}} (SOLE, NAMEORD), noops {pk: {rule, detail, candidateScenes}}"""
    inter = m['interactions']
    roles = role_map(m)
    pins, noops = {}, {}
    if len(script['scenes']) == 1 and len(inter) == 1 and not m.get('noScene') and inter[0]['confidence'] == 'order-dp':
        pins[pk(inter[0])] = dict(rule='SOLE', detail='script has 1 scene (%d) and the map 1 interaction' % script['scenes'][0]['scene'])
    for N, keys, ev, S, K, how in nameord_groups(m, script):
        pred = dict(zip(keys, S))
        conf = [k for k in keys if ev[k]['confidence'] != 'order-dp']
        if not all(pred[k] == ev[k]['headScene'] for k in conf):
            continue
        for k in keys:
            if ev[k]['confidence'] == 'order-dp' and pred[k] == ev[k]['headScene']:
                pins[pk(ev[k])] = dict(rule='NAMEORD', detail='name %s: %d event(s) <-> scenes %s (speaker keys %s via %s), %d confident anchor(s) agree' % (
                    N, len(keys), S, sorted(K), sorted({how.get(x, '?') for x in K}), len(conf)))
    claimed = set()
    for i in inter:
        if i['confidence'] != 'order-dp' or pk(i) in pins:
            for sc in i['scenes']:
                claimed.add(sc['scene'])
    anchors = [i for i in inter if i['confidence'] != 'order-dp' or pk(i) in pins]
    allsc = lambda i: [sc['scene'] for sc in i['scenes']]
    for i in inter:
        if i['confidence'] != 'order-dp' or pk(i) in pins:
            continue
        if not all(sc['role'] == 'empty-handler' and is_empty_scene(script, sc['scene']) for sc in i['scenes']):
            continue
        s = i['sequence']
        lo = max([max(allsc(a)) for a in anchors if a['sequence'] < s] + [-1])
        hi = min([min(allsc(a)) for a in anchors if s < a['sequence'] < 255] + [10 ** 9])
        pool = [sc for sc in sorted(roles) if lo < sc < hi and sc not in claimed]
        if all(roles[sc] == 'empty-handler' and is_empty_scene(script, sc) for sc in pool):
            noops[pk(i)] = dict(rule='NOOP', candidateScenes=pool, window=[lo, hi if hi < 10 ** 9 else None],
                                detail='all %d candidate handler(s) %s are return-only in the decoded script' % (len(pool), pool))
    return pins, noops


def completing_targets(st):
    if not st or st['type'] not in COMPLETING_TYPES:
        return set()
    return {x.get('id') for x in st.get('actors', []) if x.get('role') in COMPLETING_ROLES and x.get('kind') in ('ENpcResident', 'EObj')}


def weak_steps(steps, inter):
    """same gate as work/e25c/tools/scene_event_order.py (quest-battle steps excluded: not touched by this lane)"""
    weak = []
    for st in steps:
        if st.get('seq') is None or st['type'] not in NEED:
            continue
        ms = [i for i in inter if i['sequence'] == st['seq'] and i.get('completesStep')]
        tg = completing_targets(st) if st['seq'] != 0 else set()
        have = {i['actor']['id'] for i in ms}
        if not ms or (tg - have and st['seq'] != 0):
            continue            # 'unmapped' is a different blocker, kept as the original map says
        want = have if st['seq'] == 0 else tg
        if min(max(RANK.get(i['confidence'], 0) for i in ms if i['actor']['id'] == a) for a in want) < 2:
            weak.append(st['seq'])
    return weak


def refine(m, script, steps):
    pins, noops = solve(m, script)
    out = json.loads(json.dumps(m))
    n = 0
    for i in out['interactions']:
        p = pins.get(pk(i))
        if not p:
            continue
        i['e27GapOrder2Previous'] = dict(confidence=i['confidence'], basis=i['basis'])
        i['confidence'] = 'order-exact'
        i['basis'] = list(i['basis']) + ['e27gap2:' + p['rule']]
        i['e27GapOrder2'] = dict(rule=p['rule'], evidence=p['detail'], label='INFERRED' if p['rule'] != 'SOLE' else 'MEASURED-static (counts)')
        n += 1
    weak = weak_steps(steps, out['interactions'])
    out['readiness'] = dict(m['readiness'])
    out['readiness']['stepsWithOrderDpOnly'] = weak
    out['readiness']['mappedForPlay'] = not out['readiness']['stepsWithoutMapping'] and not weak
    out['readiness']['mappedButUnconfirmed'] = not out['readiness']['stepsWithoutMapping'] and bool(weak)
    out['e27GapOrder2'] = dict(lane=LANE, tool=TOOL, pinned=n, readinessBefore=m['readiness']['stepsWithOrderDpOnly'], readinessAfter=weak,
                               steps=[dict(seq=s['seq'], type=s['type'], targets=sorted(completing_targets(s))) for s in steps if s.get('seq') is not None],
                               note='head scenes unchanged; confidence order-dp -> order-exact only where SOLE/NAMEORD agree with the DP head. NOOP findings are not applied. No client run.')
    return out, pins, noops, n


def gist(script, n):
    sc = next(s for s in script['scenes'] if s['scene'] == n)
    for st in sc['steps']:
        if st.get('text'):
            return 'first line: ' + st['text'].replace('\n', ' / ')[:40]
    ks = [st['method'] for st in sc['steps'] if st['kind'] not in ('return', 'wait', 'turn', 'animation', 'position')]
    return 'no dialogue; calls: ' + (', '.join(ks[:4]) or 'none')


def speaker_check(script, n, actor_name, kn, ss):
    """True / False / None: do the scene's non-system speakers resolve to the actor's name?"""
    ks = ss.get(n, [])
    names = {kn.get(k) for k in ks}
    if not ks or not actor_name or None in names:
        return None
    return actor_name in names


def measure(m, script, steps, pins, noops, weak):
    kn, _ = key_names(script)
    ss = scene_speakers(script)
    out = []
    for st in steps:
        if st['seq'] not in weak:
            continue
        tg = completing_targets(st) if st['seq'] != 0 else None
        rows = []
        for i in m['interactions']:
            if i['sequence'] != st['seq'] or i['confidence'] != 'order-dp' or pk(i) in pins or not i.get('completesStep'):
                continue
            if tg is not None and i['actor']['id'] not in tg:
                continue
            nm = i['actor'].get('name')
            heads = [sc['scene'] for sc in i['scenes']]
            sm = [speaker_check(script, h, nm, kn, ss) for h in heads]
            row = dict(actor=i['actor']['id'], name=nm, kind=i['actor'].get('listenerKind'), dpScenes=heads,
                       dpGist=[gist(script, h) for h in heads][:3], speakerMatchesActor=sm)
            if pk(i) in noops:
                row['immaterial'] = noops[pk(i)]
                row['watch'] = 'use the object once: no text or cutscene should appear and the ToDo count should tick'
            elif False in sm:
                row['watch'] = 'the DP scene is spoken by a different name than the actor (speaker does not match actor): do not take the DP scene as the expectation, record what plays'
            else:
                row['watch'] = 'talk to the actor once and record which scene plays (first line / cutscene / system message); the DP expects the listed scene(s)'
            rows.append(row)
        if not rows:
            rows.append(dict(note='no completing order-dp interaction row left for this step in the map; reach the step and record which scene plays for each target',
                             targets=sorted(completing_targets(st))))
        out.append(dict(seq=st['seq'], type=st['type'], rows=rows))
    return out


def validate(repo):
    """NAMEORD out-of-sample check over every scene map: the rule never looks at the anchors; they are compared afterwards."""
    sc_dir = os.path.join(repo, 'data/original-client/quests/scenes')
    agree = dis = fix = 0
    for f in sorted(os.listdir(sc_dir)):
        if not f[:-5].isdigit():
            continue
        m = jl(os.path.join(sc_dir, f))
        script = jl(os.path.join(repo, 'data/story/scenes', f))
        for N, keys, ev, S, K, how in nameord_groups(m, script):
            pred = dict(zip(keys, S))
            conf = [k for k in keys if ev[k]['confidence'] != 'order-dp']
            ok = all(pred[k] == ev[k]['headScene'] for k in conf)
            if conf:
                if ok:
                    agree += 1
                else:
                    dis += 1
                    print('disagree', f, N)
            if ok:
                fix += sum(1 for k in keys if ev[k]['confidence'] == 'order-dp')
    print('NAMEORD groups with >=1 confident anchor: %d agree, %d disagree; order-dp events in agreeing groups: %d' % (agree, dis, fix))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', default=os.path.abspath(os.path.join(HERE, '..', '..', '..', '..')))
    ap.add_argument('--out', default=None)
    ap.add_argument('--records', default=None)
    ap.add_argument('--status', default=None, help='work list (quest-status.json); only the slice is taken')
    ap.add_argument('--ids', default=None, help='comma separated quest ids (default: slice 2 of 6 of the order-dp group)')
    ap.add_argument('--validate', action='store_true', help='print the NAMEORD out-of-sample check over all scene maps and exit')
    a = ap.parse_args()
    if a.validate:
        validate(a.repo)
        return
    if not a.out:
        ap.error('--out is required')
    recs = jl(a.records or os.path.join(a.repo, 'work/quest-data/cache/records.json'))
    status = {x['id']: x for x in jl(a.status or os.path.join(a.repo, 'work/codex/arr-base/quest-status.json'))}
    if a.ids:
        ids = [int(x) for x in a.ids.split(',')]
    else:
        g = sorted(x['id'] for x in status.values() if 'order-dp' in str(x.get('reason')) or 'order alone' in str(x.get('reason')))
        ids = g[1::6]
    sc_dir = os.path.join(a.repo, 'data/original-client/quests/scenes')
    base = os.path.join(a.out, 'data/original-client/quests/e27-gap-order-2')
    os.makedirs(os.path.join(base, 'scenes'), exist_ok=True)
    reg = []
    for q in ids:
        m = jl('%s/%d.json' % (sc_dir, q))
        script = jl(os.path.join(a.repo, 'data/story/scenes/%d.json' % q))
        steps = recs[str(q)]['steps']
        out, pins, noops, n = refine(m, script, steps)
        weak = out['readiness']['stepsWithOrderDpOnly']
        covered = COVERED.get(q)
        e = dict(questId=q, name=m['name'], pinned=n, orderDpStepsBefore=m['readiness']['stepsWithOrderDpOnly'], orderDpStepsAfter=weak,
                 stepsWithoutMapping=m['readiness']['stepsWithoutMapping'], questBattles=m.get('questBattleIds'),
                 otherBlockersFromWorkList=status[q]['reason'], coveredBy=covered)
        findings = [dict(seq=k[0], actor=k[1], headScene=k[2], rule=v['rule'], evidence=v['detail'], label='INFERRED' if v['rule'] != 'SOLE' else 'MEASURED-static (counts)')
                    for k, v in sorted(pins.items())]
        immaterial = [dict(seq=k[0], actor=k[1], headScene=k[2], rule='NOOP', candidateScenes=v['candidateScenes'], evidence=v['detail'],
                           label='scene immaterial (INFERRED), head OPEN') for k, v in sorted(noops.items())]
        if covered:
            e['result'] = 'covered-skipped'
            e['note'] = 'a definition record exists in lane %s: no scene file is shipped; the findings below are notes for that lane / the integrator' % covered
            e['findings'] = findings
            e['immaterial'] = immaterial
        else:
            if n:
                e['file'] = 'data/original-client/quests/e27-gap-order-2/scenes/%d.json' % q
                with open(os.path.join(base, 'scenes', '%d.json' % q), 'w', encoding='utf8', newline='\n') as f:
                    json.dump(out, f, ensure_ascii=False, indent=1)
                    f.write('\n')
            e['findings'] = findings
            e['immaterial'] = immaterial
            e['result'] = ('scene-gate-cleared' if n and not weak and not e['stepsWithoutMapping'] else 'partial' if n and weak else
                           'scene-immaterial-head-open' if immaterial else 'open')
        e['liveMeasurement'] = measure(m, script, steps, pins, noops, weak)
        reg.append(e)
    doc = dict(schema='e27-gap-order-2/1', lane=LANE, slice='order-dp group (reason has order-dp / order alone) sorted by quest id, index %% 6 == 1 (%d quests)' % len(ids), quests=reg,
               merge=['Replace data/original-client/quests/scenes/<id>.json with the file named in an entry only if you accept the INFERRED rule (NAMEORD) or the counts rule (SOLE).',
                      'The file keeps every head scene; only confidence order-dp -> order-exact on pinned interactions and readiness change. Nothing is registered in playable.json by this lane.',
                      'NOOP findings are not applied: the scene is immaterial (all candidates return-only) but the head is OPEN.',
                      'Other blockers (capabilities, kill names, quest battles) are listed per quest and are NOT cleared by this lane.'])
    with open(os.path.join(base, 'register.json'), 'w', encoding='utf8', newline='\n') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print(json.dumps([(e['questId'], e['result'], e['pinned'], e['orderDpStepsAfter']) for e in reg], ensure_ascii=False))


if __name__ == '__main__':
    main()
