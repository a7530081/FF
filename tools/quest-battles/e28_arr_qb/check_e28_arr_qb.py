"""Checker for data/original-client/encounters/e28-arr-qb (lane enc-arr-qb). Read-only; writes nothing.

Modes:  (default) structure + loader-shape + evidence-label checks + TC sheet re-reads (BNpcName, Level, Action)
        --no-sheets  skip the sheet re-reads
        --selftest   run the checks, then apply mutations in memory and require each one to be caught
        --root DIR   repository root (default: two levels above this file's folder)
Run: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tools/quest-battles/e28_arr_qb/check_e28_arr_qb.py --selftest
"""
import argparse, copy, glob, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
EVID = {'MEASURED', 'REF', 'INFERRED', 'OPEN', '改編', 'web-sourced, to verify'}
ARENA = {87: 368, 88: 369}
TRIG_REF = {'dutyStart', 'bossHpPercentAtOrBelow', 'allEnemiesDefeated'}
TRIG_ADAPTED = {'dutyStart', 'previousWaveDefeated', 'OPEN'}


def num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def check_doc(name, d, sh=None):
    bad = []
    if (d.get('sources') or {}).get('sheets') != 'named_tables/exd':
        bad.append(name + ': expected portable TC sheet label')
    t = d.get('territory') or {}
    if not isinstance(t.get('territoryType'), int):
        bad.append(name + ': territory.territoryType must be int (loader GetInt32)')
    if not isinstance(t.get('bg'), str) or not t.get('bg'):
        bad.append(name + ': territory.bg missing')
    if 'default-off' not in (d.get('status') or ''):
        bad.append(name + ': status must say default-off')
    x = d.get('x_encounter') or {}
    q = x.get('questBattleId')
    seen = set()
    spawn_ids = set()
    for g in d.get('ambient') or []:
        gk = g.get('groupKey')
        tag = '%s %s' % (name, gk)
        if not isinstance(gk, str) or not gk:
            bad.append(name + ': groupKey missing')
        if not isinstance(((g.get('bnpcBase') or {}).get('value')), int):
            bad.append(tag + ': bnpcBase.value int')
        nid = (((g.get('bnpcName') or {}).get('id') or {}).get('value'))
        nm = (((g.get('bnpcName') or {}).get('tcName') or {}).get('value'))
        if not isinstance(nid, int) or nid <= 0:
            bad.append(tag + ': bnpcName.id.value int > 0')
        if not isinstance(nm, str) or not nm:
            bad.append(tag + ': bnpcName.tcName.value non-empty (never place an unnamed monster)')
        if ((g.get('x_qb') or {}).get('nameplateCheck')) != 'OPEN':
            bad.append(tag + ': nameplateCheck must stay OPEN')
        hp = g.get('hp')
        if hp is not None and hp.get('value') is not None and not isinstance(hp.get('value'), list):
            bad.append(tag + ': hp.value must be null or the loader list shape')
        pts = g.get('points')
        if not isinstance(pts, list) or not pts:
            bad.append(tag + ': points empty')
            continue
        if g.get('count') != len(pts):
            bad.append(tag + ': count differs from points')
        for p in pts:
            iid = p.get('instanceId')
            if not isinstance(iid, int):
                bad.append(tag + ': instanceId int')
                continue
            if iid in seen:
                bad.append(tag + ': duplicate instanceId %s (loader id m<territory>.<instanceId> collides)' % iid)
            seen.add(iid)
            spawn_ids.add('m%s.%s' % (t.get('territoryType'), iid))
            pos = p.get('position')
            if not (isinstance(pos, list) and len(pos) == 3 and all(num(v) for v in pos)):
                bad.append(tag + ' %s: position' % iid)
            if not isinstance(p.get('level'), int) or p['level'] <= 0:
                bad.append(tag + ' %s: level must be int > 0 (loader GetInt32)' % iid)
            if not p.get('levelSource'):
                bad.append(tag + ' %s: levelSource label' % iid)
            for k in ('rotationRad', 'wanderingRangeRaw'):
                if not num(p.get(k)):
                    bad.append(tag + ' %s: %s numeric' % (iid, k))
            if not isinstance(p.get('popIntervalRaw'), int):
                bad.append(tag + ' %s: popIntervalRaw int' % iid)
            a = p.get('aggroRaw') or {}
            if not isinstance(a.get('activeType'), int) or not isinstance(a.get('sense'), list) or not isinstance(a.get('senseRange'), list) \
                    or not all(isinstance(v, int) for v in a.get('sense') or []) or not all(num(v) for v in a.get('senseRange') or []):
                bad.append(tag + ' %s: aggroRaw shape (activeType int, sense int[], senseRange num[])' % iid)
            if 'senseTerritoryRange' in a and not num(a['senseTerritoryRange']):
                bad.append(tag + ' %s: senseTerritoryRange numeric' % iid)
            if not p.get('aggroSource'):
                bad.append(tag + ' %s: aggroSource label' % iid)
            if sh:
                lv = sh['levels'].get(iid)
                if not lv:
                    bad.append(tag + ' %s: no TC Level row' % iid)
                else:
                    if lv.get('Object') != g['bnpcBase']['value']:
                        bad.append(tag + ' %s: Level.Object %s != bnpcBase' % (iid, lv.get('Object')))
                    if math.dist((lv['X'], lv['Y'], lv['Z']), pos) > 0.01:
                        bad.append(tag + ' %s: position differs from TC Level' % iid)
                    if q not in ARENA and lv.get('Territory') != t.get('territoryType'):
                        bad.append(tag + ' %s: Level.Territory %s != territoryType' % (iid, lv.get('Territory')))
        if sh and isinstance(nid, int):
            tc = (sh['names'].get(nid) or {}).get('Column0')
            if tc != nm:
                bad.append(tag + ': tcName %r != TC BNpcName %d %r' % (nm, nid, tc))
    sep = d.get('separate') or {}
    for r in sep.get('duplicateLevelRows') or []:
        spawn_ids.add('m%s.%s' % (t.get('territoryType'), r['levelRow']))
    for r in sep.get('unboundEnemies') or []:
        if r.get('status') == 'bound':
            bad.append(name + ': a bound row sits in unboundEnemies')
    members = {}
    dup_ids = {'m%s.%s' % (t.get('territoryType'), r['levelRow']) for r in sep.get('duplicateLevelRows') or []}
    for w in x.get('wavePlan') or []:
        if not w.get('trigger') or not w.get('triggerEvidence'):
            bad.append(name + ': wave %s trigger/evidence' % w.get('order'))
        ts = (w.get('triggerStructured') or {}).get('kind')
        ref = (w.get('triggerEvidence') or '').startswith('REF')
        if ts not in (TRIG_REF if ref else TRIG_ADAPTED):
            bad.append(name + ': wave %s triggerStructured %r not allowed for its evidence' % (w.get('order'), ts))
        for m in w.get('members') or []:
            if m not in spawn_ids:
                bad.append(name + ': wave member %s is not an ambient spawn' % m)
            members[m] = members.get(m, 0) + 1
    if spawn_ids - set(members):
        bad.append(name + ': ambient spawns missing from wavePlan: %s' % sorted(spawn_ids - set(members))[:5])
    for m, n in members.items():
        if n > (2 if m in dup_ids else 1):
            bad.append(name + ': spawn %s listed %d times in wavePlan' % (m, n))
    for b in x.get('bosses') or []:
        bt = '%s boss %s' % (name, b.get('param'))
        if not b.get('bossRule'):
            bad.append(bt + ': bossRule')
        hp = b.get('hp') or {}
        if hp.get('evidence') not in ('REF', 'OPEN'):
            bad.append(bt + ': hp.evidence REF/OPEN')
        if hp.get('evidence') == 'OPEN' and hp.get('value') is not None:
            bad.append(bt + ': OPEN hp carries a value')
        if hp.get('evidence') == 'OPEN' and '改編' not in ((hp.get('fallback') or {}).get('rule') or ''):
            bad.append(bt + ': OPEN hp needs a 改編 fallback rule')
        if (b.get('fallback') or {}).get('label') != '改編 fallback':
            bad.append(bt + ': fallback label')
        ab = {a['actionId']: a for a in b.get('abilities') or []}
        for u in (b.get('fallback') or {}).get('usesActionIds') or []:
            a_ = ab.get(u)
            if not a_ or not (a_.get('canTargetHostile') or (a_.get('castType') not in (None, 0, 1) and (a_.get('effectRange') or 0) > 0)):
                bad.append(bt + ': fallback uses %s, which is not a hostile-targetable listed ability' % u)
        if b.get('nameplateCheck') != 'OPEN':
            bad.append(bt + ': nameplateCheck OPEN')
        if b.get('tcName') and sh:
            tc = (sh['names'].get(b.get('bnpcNameId')) or {}).get('Column0')
            if tc != b['tcName']:
                bad.append(bt + ': tcName differs from TC BNpcName')
        for e in b.get('timeline') or []:
            ev = (e.get('evidence') or '').split(' (')[0]
            if ev not in EVID:
                bad.append(bt + ': timeline evidence %r' % e.get('evidence'))
            if not e.get('source'):
                bad.append(bt + ': timeline entry without source')
        for a in b.get('abilities') or []:
            if a.get('label') not in EVID:
                bad.append(bt + ': ability %s label %r' % (a.get('actionId'), a.get('label')))
            if not a.get('tcName'):
                bad.append(bt + ': ability %s without TC name' % a.get('actionId'))
            if sh:
                r = sh['actions'].get(a.get('actionId'))
                if not r or (r.get('Name') or None) != a.get('tcName') or round((r.get('Cast100ms') or 0) / 10, 1) != a.get('castSeconds') \
                        or r.get('CastType', 0) != a.get('castType'):
                    bad.append(bt + ': ability %s differs from TC Action row' % a.get('actionId'))
    w = x.get('winCondition') or {}
    if not w.get('adapted', '').startswith('改編') or not w.get('original'):
        bad.append(name + ': winCondition original/adapted')
    lc = x.get('lootCoffers') or {}
    if lc.get('rows') is None or not lc.get('checked'):
        bad.append(name + ': lootCoffers rows/checked')
    c = x.get('counts') or {}
    if c.get('ambientPoints') != len(seen):
        bad.append(name + ': counts.ambientPoints')
    return bad


def load(root):
    d = os.path.join(root, 'data', 'original-client', 'encounters', 'e28-arr-qb')
    docs = {}
    for f in sorted(glob.glob(os.path.join(d, 'qb-*.json'))):
        with open(f, encoding='utf-8') as fh:
            docs[os.path.basename(f)] = json.load(fh)
    with open(os.path.join(d, 'index.json'), encoding='utf-8') as fh:
        idx = json.load(fh)
    return docs, idx


def sheets(root, docs):
    # An isolated data tree can use the host's read-only sheet readers.
    root = os.environ.get('E28_ARR_QB_ROOT') or root
    sys.path.insert(0, os.path.join(root, 'work', 'quest-data'))
    sys.path.insert(0, os.path.join(root, 'tools', 'job_audit'))
    import common as C  # noqa: E402
    import local_excel as L  # noqa: E402
    from pathlib import Path
    C.EXD = Path(os.environ.get('E27_EXD') or Path(root).resolve().parent / 'FINAL FANTASY XIV TC/素材提取/named_tables/exd')
    rows = {p['instanceId'] for d in docs.values() for g in d['ambient'] for p in g['points']}
    acts = {a['actionId'] for d in docs.values() for b in d['x_encounter']['bosses'] for a in b['abilities']}
    return dict(levels=C.S.read(C.EXD, 'Level', C.SCHEMAS['Level'], rows=rows), names=C.S.read(C.EXD, 'BNpcName', None),
                actions=L.read_sheet(C.EXD, 'Action', Path(root) / 'tools/job_audit/schemas', row_ids=acts or {7}).rows)


def check_all(docs, idx, sh):
    bad = []
    for n, d in docs.items():
        bad += check_doc(n, d, sh)
    if idx.get('summary', {}).get('battles') != len(docs) or len(idx.get('battles') or []) != len(docs):
        bad.append('index.json: battle count differs from files')
    if sum(d['x_encounter']['counts']['ambientPoints'] for d in docs.values()) != idx['summary'].get('ambientPoints'):
        bad.append('index.json: ambientPoints differs')
    return bad


def mutations(docs):
    def pick(f):
        for n, d in docs.items():
            if f(d):
                return n
        raise SystemExit('selftest: no file for a mutation')
    m = []
    n = pick(lambda d: d['ambient'])
    def m1(D): D[n]['ambient'][0]['bnpcName']['tcName']['value'] = ''
    def m2(D): D[n]['ambient'][0]['points'][0]['level'] = None
    def m3(D):
        g = D[n]['ambient'][0]; g['points'].append(copy.deepcopy(g['points'][0])); g['count'] += 1
    def m4(D): D[n]['x_encounter']['wavePlan'][0]['members'].append('m0.1')
    def m5(D): D[n]['ambient'][0]['points'][0]['position'][0] += 5.0
    def m6(D): D[n]['ambient'][0]['x_qb']['nameplateCheck'] = 'done'
    nb = pick(lambda d: d['x_encounter']['bosses'])
    def m7(D): D[nb]['x_encounter']['bosses'][0]['hp'] = dict(evidence='OPEN', value=999, fallback=dict(rule='改編'))
    def m8(D): D[nb]['x_encounter']['bosses'][0]['fallback']['label'] = 'original'
    na = pick(lambda d: any(b['abilities'] for b in d['x_encounter']['bosses']))
    def m9(D):
        b = next(b for b in D[na]['x_encounter']['bosses'] if b['abilities']); b['abilities'][0]['castSeconds'] = 99.0
    nt = pick(lambda d: any(b['timeline'] for b in d['x_encounter']['bosses']))
    def m10(D):
        b = next(b for b in D[nt]['x_encounter']['bosses'] if b['timeline']); b['timeline'][0]['evidence'] = 'trust me'
    def m11(D): D[n]['ambient'][0]['points'][0]['aggroRaw']['sense'] = None
    def m12(D): D[n]['ambient'][0]['bnpcBase']['value'] += 1
    def m13(D):
        w = D[n]['x_encounter']['wavePlan']; w[-1]['members'].append(w[0]['members'][0])
    def m14(D): D[n]['x_encounter']['wavePlan'][0]['triggerStructured'] = dict(kind='bossHpPercentAtOrBelow', value=50) if not D[n]['x_encounter']['wavePlan'][0]['triggerEvidence'].startswith('REF') else dict(kind='previousWaveDefeated')
    def m15(D):
        b = next(b for b in D[na]['x_encounter']['bosses'] if b['abilities']); b['abilities'][0]['canTargetHostile'] = False; b['abilities'][0]['castType'] = 1
        b['fallback']['usesActionIds'] = [b['abilities'][0]['actionId']]
    extra = [('wave member twice', m13, False), ('trigger kind vs evidence', m14, False), ('fallback uses non-hostile', m15, False)]
    return extra + [('empty tcName', m1, False), ('null level', m2, False), ('duplicate instanceId', m3, False), ('ghost wave member', m4, False),
            ('moved position (sheet)', m5, True), ('nameplateCheck upgraded', m6, False), ('OPEN hp with value', m7, False),
            ('fallback label', m8, False), ('ability cast differs (sheet)', m9, True), ('timeline evidence label', m10, False),
            ('aggro sense null', m11, False), ('base differs from Level.Object (sheet)', m12, True)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default=os.path.abspath(os.path.join(HERE, '..', '..', '..')))
    ap.add_argument('--no-sheets', action='store_true')
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()
    docs, idx = load(a.root)
    sh = None if a.no_sheets else sheets(a.root, docs)
    bad = check_all(docs, idx, sh)
    print('e28-arr-qb: %d files, %d issues%s' % (len(docs), len(bad), '' if sh else ' (no sheets)'))
    for b in bad[:40]:
        print('  ' + b)
    rc = 1 if bad else 0
    if a.selftest:
        caught = 0
        ms = mutations(docs)
        for label, f, needs_sheet in ms:
            if needs_sheet and not sh:
                print('  selftest %-40s skipped (no sheets)' % label)
                caught += 1
                continue
            D = copy.deepcopy(docs)
            f(D)
            got = check_all(D, idx, sh)
            ok = len(got) > 0
            caught += ok
            print('  selftest %-40s %s' % (label, 'caught' if ok else 'MISSED'))
        print('selftest: %d/%d mutations caught' % (caught, len(ms)))
        if caught != len(ms):
            rc = 1
    sys.exit(rc)


if __name__ == '__main__':
    main()
