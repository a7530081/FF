"""Checker for lane gap-order-2.  Read-only.  Usage (venv python, -I -B -X utf8):
  check_gap_order_2.py [--repo <repo root>] [--defs <root holding data/original-client/quests/e27-gap-order-2>] [--no-sheets]
Checks:
  1. every scenes/<id>.json equals the repo scene map except the e27 fields (heads, actors, scenes, roles unchanged);
  2. every pin is re-derived from the decoded script by build_gap_order_2.solve and its head equals the DP head;
  3. readiness recomputed from the embedded step targets equals the stored one;
  4. register.json: every entry (all 29, also the open ones) has its quest name equal to the installed TC Quest sheet Name, every actor id
     in findings / immaterial / liveMeasurement has the name of the ENpcResident (Singular) or EObjName sheet, NOOP candidates are
     return-only in the decoded script, files and pin counts agree with register, results agree with the data
     (cleared only when no order-dp step is left), every non-cleared quest with open order-dp steps has >= 1 measurement row.
  5. all actor / EObj names inside the scene files equal the sheets.
Exit 1 on any error."""
import argparse, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_gap_order_2 as B  # noqa: E402

EXD = os.environ.get('E27_TC_TABLES', 'D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')  # read-only TC named_tables; override with --tables or E27_TC_TABLES
ALLOWED_I_KEYS = {'e27GapOrder2', 'e27GapOrder2Previous', 'confidence', 'basis'}
RESULTS = ('scene-gate-cleared', 'partial', 'scene-immaterial-head-open', 'open', 'covered-skipped')


def jl(p):
    with open(p, encoding='utf8') as f:
        return json.load(f)


def sheets(repo, qids, enpc_ids, eobj_ids):
    sys.path.insert(0, os.path.join(repo, 'tools/story'))
    import _msq_schema as S
    from pathlib import Path
    exd = Path(EXD)
    qs = Path(repo) / 'state/test-work/story-schemas/04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml'
    quest = {k: v['Name'] for k, v in S.read(exd, 'Quest', qs, rows=set(qids), want={'Name'}).items()}
    e = S.read(exd, 'ENpcResident', Path(repo) / 'tools/engine_route/town_schemas/ENpcResident.yml', rows=set(enpc_ids), want={'Singular'}) if enpc_ids else {}
    eo = S.read(exd, 'EObjName', None, want={'Column0'})
    return quest, {k: v['Singular'] for k, v in e.items()}, {k: eo[k]['Column0'] for k in eobj_ids if k in eo}


def actor_ids(reg):
    """(id, name or None, where) for every actor mentioned in the register"""
    out = []
    for e in reg['quests']:
        for f in e.get('findings', []) + e.get('immaterial', []):
            out.append((f['actor'], None, 'q%d finding' % e['questId']))
        for m in e.get('liveMeasurement', []):
            for r in m['rows']:
                if 'actor' in r:
                    out.append((r['actor'], r.get('name'), 'q%d measurement' % e['questId']))
    return out


def check_file(repo, path, errs, names, use_sheets):
    d = jl(path)
    q = d['questId']
    tag = 'scenes %d' % q
    base = jl(os.path.join(repo, 'data/original-client/quests/scenes/%d.json' % q))
    script = jl(os.path.join(repo, 'data/story/scenes/%d.json' % q))
    if len(d['interactions']) != len(base['interactions']):
        errs.append('%s: interaction count changed' % tag)
        return d
    for a, b in zip(d['interactions'], base['interactions']):
        if {k: v for k, v in a.items() if k not in ALLOWED_I_KEYS} != {k: v for k, v in b.items() if k not in ALLOWED_I_KEYS}:
            errs.append('%s: interaction seq %s actor %s changed beyond e27 fields' % (tag, a['sequence'], a['actor'].get('id')))
        if 'e27GapOrder2' in a:
            if a['e27GapOrder2Previous']['confidence'] != b['confidence'] or b['confidence'] != 'order-dp':
                errs.append('%s: pin on an interaction that was not order-dp' % tag)
            if a['confidence'] != 'order-exact' or ('e27gap2:' + a['e27GapOrder2']['rule']) not in a['basis'] or a['e27GapOrder2']['rule'] == 'NOOP':
                errs.append('%s: pin label wrong' % tag)
        elif a != b:
            errs.append('%s: unpinned interaction differs' % tag)
    for k in set(d) | set(base):
        if k not in ('interactions', 'readiness', 'e27GapOrder2') and d.get(k) != base.get(k):
            errs.append('%s: top-level field %s differs from repo map' % (tag, k))
    pins, _ = B.solve(base, script)
    mine = {B.pk(i): i['e27GapOrder2']['rule'] for i in d['interactions'] if 'e27GapOrder2' in i}
    if mine != {k: v['rule'] for k, v in pins.items()}:
        errs.append('%s: pinned set differs from re-derivation' % tag)
    for i in d['interactions']:
        e = i.get('e27GapOrder2')
        if e and e['rule'] == 'SOLE' and len(script['scenes']) != 1:
            errs.append('%s: SOLE but script has %d scenes' % (tag, len(script['scenes'])))
        if e and e['rule'] == 'NAMEORD':
            kn, _h = B.key_names(script)
            sp = B.scene_speakers(script)
            for sc in i['scenes']:
                ks = sp.get(sc['scene'], [])
                if not ks or any(kn.get(k) != i['actor'].get('name') for k in ks):
                    errs.append('%s: NAMEORD scene %d speakers %s do not all resolve to %s' % (tag, sc['scene'], ks, i['actor'].get('name')))
    steps = [dict(seq=s['seq'], type=s['type'], actors=[dict(id=t, role='target', kind='ENpcResident' if t < 2000000 else 'EObj') for t in s['targets']])
             for s in d['e27GapOrder2']['steps']]
    weak = B.weak_steps(steps, d['interactions'])
    if weak != d['readiness']['stepsWithOrderDpOnly'] or weak != d['e27GapOrder2']['readinessAfter']:
        errs.append('%s: readiness recompute %s vs stored %s' % (tag, weak, d['readiness']['stepsWithOrderDpOnly']))
    if d['readiness']['mappedForPlay'] and (weak or d['readiness']['stepsWithoutMapping']):
        errs.append('%s: mappedForPlay with open steps' % tag)
    for i in d['interactions']:
        a = i['actor']
        if a.get('name') and a['id'] in names and names[a['id']] != a['name']:
            errs.append('%s: name of %s is %r, sheet says %r' % (tag, a['id'], a['name'], names[a['id']]))
        elif a.get('name') and use_sheets and a['listenerKind'] in ('npc', 'eobj') and a['id'] not in names:
            errs.append('%s: no sheet row for %s %s' % (tag, a['listenerKind'], a['id']))
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', default=os.path.abspath(os.path.join(HERE, '..', '..', '..', '..')))
    ap.add_argument('--defs', default=None)
    ap.add_argument('--no-sheets', action='store_true')
    ap.add_argument('--tables', default=EXD, help='TC named_tables/exd folder (read-only)')
    a = ap.parse_args()
    globals()['EXD'] = a.tables
    lane = os.path.join(a.defs, 'data/original-client/quests/e27-gap-order-2') if a.defs else HERE
    reg = jl(os.path.join(lane, 'register.json'))
    errs = []
    files = []
    sd = os.path.join(lane, 'scenes')
    if os.path.isdir(sd):
        files = [os.path.join(sd, f) for f in sorted(os.listdir(sd)) if f.endswith('.json')]
    docs = [jl(f) for f in files]
    use = not a.no_sheets
    quest, enpc, eobj = {}, {}, {}
    ids = actor_ids(reg)
    if use:
        e_ids = {x[0] for x in ids if 1000000 <= x[0] < 2000000} | {i['actor']['id'] for d in docs for i in d['interactions'] if i['actor'].get('listenerKind') == 'npc'}
        o_ids = {x[0] for x in ids if 2000000 <= x[0] < 3000000} | {i['actor']['id'] for d in docs for i in d['interactions'] if i['actor'].get('listenerKind') == 'eobj'}
        quest, enpc, eobj = sheets(a.repo, [e['questId'] for e in reg['quests']], e_ids, o_ids)
    else:
        print('NOTE: --no-sheets: names were NOT checked against the TC sheets')
    names = {**enpc, **eobj}
    got = {}
    for f in files:
        d = check_file(a.repo, f, errs, names, use)
        got[d['questId']] = d
        print('%d %s: pinned %d, order-dp steps %s -> %s' % (d['questId'], d['name'], d['e27GapOrder2']['pinned'], d['e27GapOrder2']['readinessBefore'],
                                                                d['readiness']['stepsWithOrderDpOnly']))
    # register
    if len(reg['quests']) != len({e['questId'] for e in reg['quests']}):
        errs.append('register: duplicate quest ids')
    for e in reg['quests']:
        q = e['questId']
        t = 'register %d' % q
        if e['result'] not in RESULTS:
            errs.append('%s: unknown result %s' % (t, e['result']))
        if use and quest.get(q) != e['name']:
            errs.append('%s: name %r, Quest sheet says %r' % (t, e['name'], quest.get(q)))
        if e.get('file'):
            d = got.get(q)
            if not d:
                errs.append('%s: file listed but not found' % t)
            elif d['e27GapOrder2']['pinned'] != e['pinned'] or d['readiness']['stepsWithOrderDpOnly'] != e['orderDpStepsAfter']:
                errs.append('%s: disagrees with its file' % t)
        elif e['pinned'] and not e['coveredBy']:
            errs.append('%s: pins without a file' % t)
        if e['result'] == 'scene-gate-cleared' and (e['orderDpStepsAfter'] or e['stepsWithoutMapping']):
            errs.append('%s: cleared with open steps' % t)
        if e['result'] in ('open', 'partial', 'scene-immaterial-head-open', 'covered-skipped') and e['orderDpStepsAfter'] and not any(
                m['rows'] for m in e['liveMeasurement']):
            errs.append('%s: open order-dp steps %s but no measurement row' % (t, e['orderDpStepsAfter']))
        if e['orderDpStepsAfter'] and {m['seq'] for m in e['liveMeasurement']} != set(e['orderDpStepsAfter']):
            errs.append('%s: measurement steps %s != open steps %s' % (t, sorted(m['seq'] for m in e['liveMeasurement']), e['orderDpStepsAfter']))
        script = jl(os.path.join(a.repo, 'data/story/scenes/%d.json' % q))
        for f in e.get('immaterial', []):
            for sc in f['candidateScenes']:
                if not B.is_empty_scene(script, sc):
                    errs.append('%s: NOOP candidate scene %d is not return-only' % (t, sc))
    if use:
        for aid, nm, where in ids:
            if aid < 1000000 or aid >= 3000000:
                continue
            sheet = names.get(aid)
            if sheet is None:
                errs.append('%s: actor %s has no sheet row' % (where, aid))
            elif nm is not None and nm != sheet:
                errs.append('%s: actor %s named %r, sheet says %r' % (where, aid, nm, sheet))
    for q in got:
        if q not in {e['questId'] for e in reg['quests'] if e.get('file')}:
            errs.append('file %d not in register' % q)
    for e in errs:
        print('ERROR', e)
    print('%d scene file(s), %d register entries, %d error(s)' % (len(files), len(reg['quests']), len(errs)))
    sys.exit(1 if errs else 0)


if __name__ == '__main__':
    main()
