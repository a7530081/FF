"""E27 lane c5-sb-currents checker. Read-only. Usage: REPO_ROOT=. python -I -B -X utf8 data/original-client/e27-sb-currents/check_sb_currents.py [--root R] [--dir D] [--selftest]
--dir = folder holding sb-currents.json (default: this file's folder).  Exit 0 = no failures.  Needs the TC sheets (read-only) for the SHEETS part;
without them only the structural / cross-copy parts run (printed as SKIP)."""
import copy, hashlib, json, os, struct, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'work/codex/takeover3/sb-audit'))
from sb_profile import STATIC, OPT_IN, defaults, exd_path


HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get('REPO_ROOT') or HERE.parents[2])
DIR = HERE
args = sys.argv[1:]
if '--root' in args:
    ROOT = Path(args[args.index('--root') + 1])
if '--dir' in args:
    DIR = Path(args[args.index('--dir') + 1])
ROOT = ROOT.resolve()
BIT_BASE = 0x2B0000
EXD = exd_path()
TOL = 0.001


def J(p):
    return json.loads(Path(p).read_text(encoding='utf8'))


# ---- rule model (pure data; reference only, nothing in src/ reads it). INFERRED from the sheet structure: one set per zone, one bit per AetherCurrent row.
def opens(zone, completed_quests, attuned):
    """Flight-eligible zone (before the mount/duty gates) = every current of the zone's set is done: quest slots by completed quest id, field slots by attuned current id."""
    for c in zone['currents']:
        if c['kind'] == 'quest':
            if c['quest'] not in completed_quests:
                return False
        elif c['current'] not in attuned:
            return False
    return True


def check(data, ctx, fails, info):
    def chk(ok, msg):
        if not ok:
            fails.append(msg)

    zs = data['zones']
    allc = [c for z in zs for c in z['currents']]
    chk(data['schema'] == 'e27-sb-currents/1', 'schema')
    chk([z['zone'] for z in zs] == [612, 613, 620, 614, 621, 622], 'zone order/ids %s' % [z['zone'] for z in zs])
    chk([z['group'] for z in zs] == [7, 8, 9, 10, 11, 12], 'group ids')
    chk(len(allc) == 54 and sum(c['kind'] == 'quest' for c in allc) == 30 and sum(c['kind'] == 'field' for c in allc) == 24, 'counts 54/30/24: %d' % len(allc))
    ids = [c['current'] for c in allc]
    chk(len(set(ids)) == 54 and all(c['bit'] == c['current'] - BIT_BASE and 0 <= c['bit'] < 448 for c in allc), 'bit == row-0x2B0000 within 0..447, unique')
    for z in zs:
        k = [c['kind'] for c in z['currents']]
        chk(k.count('quest') == 5 and k.count('field') == 4, 'zone %d 5 quest + 4 field' % z['zone'])
        chk(z['mountAllowed'] and z['intendedUse'] == 1, 'zone %d mount/intendedUse' % z['zone'])
        chk(len({c['slot'] for c in z['currents']}) == len(z['currents']) and all(0 <= c['slot'] < 15 for c in z['currents']), 'zone %d slots' % z['zone'])
    chk(all(c['eobjName'] == '風脈泉' and c['levelType'] == 45 for c in allc if c['kind'] == 'field'), 'field eobjName/levelType')
    qs = [c['quest'] for c in allc if c['kind'] == 'quest']
    chk(len(set(qs)) == 30, 'quest ids unique')
    msq = [c['quest'] for c in allc if c['kind'] == 'quest' and c['story'] and c['story']['inScenarioTree'] and c['story']['genreId'] in (6, 7)]
    chk(len(msq) == 6 and sum(1 for z in zs for c in z['currents'] if c['kind'] == 'quest' and c['story'] and c['story']['inScenarioTree']) == 6, 'exactly 6 MSQ quest currents (one per zone), got %d' % len(msq))
    for c in allc:
        if c['kind'] == 'quest':
            s = c['story']
            chk(s is not None and s['name'] == c['questName'] and s['expansionId'] == 2, 'quest %d story name/expansion' % c['quest'])
    # rule model tests
    for z in zs:
        done = {c['quest'] for c in z['currents'] if c['kind'] == 'quest'}
        att = {c['current'] for c in z['currents'] if c['kind'] == 'field'}
        chk(opens(z, done, att), 'opens(all) %d' % z['zone'])
        for c in z['currents']:
            d2, a2 = set(done), set(att)
            (d2.discard(c['quest']) if c['kind'] == 'quest' else a2.discard(c['current']))
            chk(not opens(z, d2, a2), 'opens(all but %d) must be false' % c['current'])
        other = [c for y in zs if y is not z for c in y['currents']]
        chk(not opens(z, {c['quest'] for c in other if c['kind'] == 'quest'}, {c['current'] for c in other if c['kind'] == 'field'}), 'other zones cannot open %d' % z['zone'])
    # cross-copy equality (n/54)
    n = 0
    cfg = ctx.get('config')
    if cfg is not None:
        by = {g['id']: g for g in cfg['groups']}
        for z in zs:
            g = by.get(z['group'])
            chk(g is not None and g['territories'] == [{'id': z['zone'], 'name': z['name'], 'exVersion': 2}], 'config/travel/flight.json group %d territory' % z['group'])
            if g is None:
                continue
            m = {c['id']: c for c in g['currents']}
            chk(set(m) == {c['current'] for c in z['currents']}, 'config group %d current ids' % z['group'])
            for c in z['currents']:
                o = m.get(c['current'])
                if o is None:
                    continue
                if c['kind'] == 'quest':
                    ok = o.get('questId') == c['quest'] and o.get('questName') == c['questName']
                else:
                    ok = o.get('eObjId') == c['eobj'] and o.get('levelId') == c['level'] and all(abs(a - b) < TOL for a, b in zip(o['position'], c['position']))
                chk(ok, 'config current %d differs' % c['current'])
                n += ok
        info.append('cross-copy config/travel/flight.json: %d/54 currents equal' % n)
    e17 = ctx.get('e17')
    if e17 is not None:
        m = 0
        for z in zs:
            s = e17['sets'].get(str(z['group']))
            ok = s is not None and s['owner'] == z['zone'] and s['territories'] == [z['zone']] and s['currents'] == [c['current'] for c in sorted(z['currents'], key=lambda c: c['slot'])]
            chk(ok, 'flight-e17.json set %d differs' % z['group'])
            m += ok
        chk(not any(str(g) in e17.get('milestones', {}) for g in range(7, 13)), 'flight-e17.json already has a milestone for sets 7-12 (this lane proposes none)')
        info.append('cross-copy flight-e17.json: %d/6 sets equal; milestones for 7-12: %s' % (m, [g for g in range(7, 13) if str(g) in e17.get('milestones', {})]))
    nat = ctx.get('codex')
    if nat is not None:
        cz = {z['zone']: z for z in nat['zones'] if z['exVersion'] == 2}
        k = 0
        for z in zs:
            o = cz.get(z['zone'])
            ok = o is not None and [(c['slot'], c['current'], c.get('quest', 0)) for c in o['currents']] == [(c['slot'], c['current'], c.get('quest', 0)) for c in z['currents']]
            ok = ok and all(a.get('eobj', 0) == b.get('eobj', 0) and a.get('level', 0) == b.get('level', 0) and all(abs(p - q) < TOL for p, q in zip(a.get('position', [0, 0, 0]), b.get('position', [0, 0, 0]))) for a, b in zip(o['currents'], z['currents'])) if o else False
            chk(ok, 'codex native.json zone %d differs' % z['zone'])
            k += ok
        info.append('cross-copy codex flight-currents/native.json (proposal data, re-derived here, not trusted): %d/6 zones equal' % k)


def sheets_part(data, fails, info):
    sys.path.insert(0, str(ROOT / 'tools' / 'store'))
    from exdio import Exh, load_page, read_col  # noqa

    def chk(ok, msg):
        if not ok:
            fails.append(msg)

    def scan(name, cols):
        h = Exh(name, EXD)
        for st, _ in h.pages:
            for key, _, _, _, body in load_page(name, st, root=EXD)[3]:
                yield key, [read_col(h, body, i) for i in cols]
    for s, hx in data['sheetHeaders'].items():
        chk(hashlib.sha256((EXD / (s + '.exh')).read_bytes()).hexdigest() == hx, 'sheet header changed: ' + s)
    # column proofs
    lay = J(ROOT / 'tools/story/tc-layout.json')['sheets']
    lh = Exh('Level', EXD)
    for col, field in ((0, 'X'), (1, 'Y'), (2, 'Z'), (5, 'Type'), (6, 'Object'), (9, 'Territory')):
        chk(list(lh.cols[col]) == lay['Level']['fields'][field], 'Level col %d is not %s per tc-layout' % (col, field))
    th = Exh('TerritoryType', EXD)
    chk(list(th.cols[5]) == lay['TerritoryType']['fields']['PlaceName'], 'TerritoryType col5 PlaceName')
    terr = J(ROOT / 'data/original-client/travel/territories.json')['territories']
    tt = {k: v for k, v in scan('TerritoryType', [17, 9])}
    use = dict(scan('TerritoryIntendedUse', [8, 11]))
    bad = [t['territory'] for t in terr if t['territory'] in tt and (tt[t['territory']][0] != t['mountAllowed'] or tt[t['territory']][1] != t['intendedUse'] or (use[t['intendedUse']][0], use[t['intendedUse']][1]) != (t['enableRidePillion'], t['enableReturn']))]
    chk(not bad and len(terr) == 369, 'TerritoryType Mount/IntendedUse or IntendedUse [8,11] disagree with travel/territories.json (369): %s' % bad[:5])
    # independent re-derivation of the table
    sets = dict(scan('AetherCurrentCompFlgSet', list(range(16))))
    cur = dict(scan('AetherCurrent', [0]))
    quest = dict(scan('Quest', [0]))
    place = dict(scan('PlaceName', [0]))
    ename = dict(scan('EObjName', [0]))
    eobj = {k: v[0] for k, v in scan('EObj', [9])}
    ttf = dict(scan('TerritoryType', [29, 32, 5]))
    sb = {z for z, (ver, back, pl) in ttf.items() if ver == 2 and back}
    chk(sb == {z['zone'] for z in data['zones']}, 'TerritoryType rows with ExVersion 2 and a set differ from the data zones: %s' % sorted(sb))
    for g, (zone, *sl) in sets.items():
        if zone in sb:
            chk(ttf[zone][1] == g, 'back-reference %d' % zone)
    chk(all(sets[z['group']][0] == z['zone'] and ttf[z['zone']][1] == z['group'] for z in data['zones']), 'set<->territory round trip')
    lv = {}
    for lid, (z, t, o, x, y, zz) in scan('Level', [9, 5, 6, 0, 1, 2]):
        lv.setdefault((z, o), []).append((lid, t, [x, y, zz]))
    for z in data['zones']:
        chk(place[ttf[z['zone']][2]][0] == z['name'], 'PlaceName %d' % z['zone'])
        chk([(c['slot'], c['current']) for c in z['currents']] == [(i, c) for i, c in enumerate(sets[z['group']][1:]) if c], 'slot list %d' % z['zone'])
        for c in z['currents']:
            q = cur[c['current']][0]
            if c['kind'] == 'quest':
                chk(q == c['quest'] and quest[q][0] == c['questName'], 'quest current %d' % c['current'])
            else:
                chk(q == 0 and eobj[c['eobj']] == c['current'] and ename[c['eobj']][0] == '風脈泉', 'field eobj %d Data/name' % c['eobj'])
                chk(sum(1 for d in eobj.values() if d == c['current']) == 1, 'EObj.Data %d unique' % c['current'])
                rows = lv.get((z['zone'], c['eobj']), [])
                chk(len(rows) == 1 and rows[0][0] == c['level'] and rows[0][1] == 45 and all(abs(a - b) < 1e-9 for a, b in zip(rows[0][2], c['position'])), 'Level row %d' % c['level'])
    info.append('SHEETS: header hashes, column proofs, 369 territory flag cross-check, re-derivation: done')


def main():
    fails, info = [], []
    data = J(DIR / 'sb-currents.json')
    ctx = {}
    for key, rel in (('config', 'config/travel/flight.json'), ('e17', 'data/original-client/travel/flight-e17.json'), ('codex', 'work/codex/expansion-handoff/flight-currents/native.json')):
        p = ROOT / rel
        if p.exists():
            ctx[key] = J(p)
        else:
            info.append('SKIP cross-copy %s (missing)' % rel)
    check(data, ctx, fails, info)
    if EXD.exists():
        sheets_part(data, fails, info)
    else:
        info.append('SKIP sheets part (%s missing)' % EXD)
    # volatile repo state: printed only
    cat = {t['territory'] for t in J(ROOT / 'data/original-client/travel/territories.json')['territories']}
    for z in data['zones']:
        info.append('INFO zone %d %s: travel catalog %s, npcs file %s, spawns file %s' % (z['zone'], z['name'], z['zone'] in cat, (ROOT / ('data/original-client/npcs/%d.json' % z['zone'])).exists(), (ROOT / ('data/original-client/spawns/%d.json' % z['zone'])).exists()))
    if '--selftest' in args:
        base = copy.deepcopy(data)
        muts = {
            'bit': lambda d: d['zones'][0]['currents'][0].__setitem__('bit', 3),
            'quest id': lambda d: d['zones'][1]['currents'][0].__setitem__('quest', 1),
            'name': lambda d: d['zones'][2]['currents'][1].__setitem__('questName', 'x'),
            'position': lambda d: d['zones'][3]['currents'][-1]['position'].__setitem__(0, 0.0),
            'eobj name': lambda d: d['zones'][4]['currents'][-1].__setitem__('eobjName', 'x'),
            'drop current': lambda d: d['zones'][5]['currents'].pop(),
            'level row': lambda d: d['zones'][0]['currents'][-1].__setitem__('level', 1),
        }
        ok = True
        for k, f in muts.items():
            d = copy.deepcopy(base)
            f(d)
            f2, i2 = [], []
            try:
                check(d, ctx, f2, i2)
                if EXD.exists():
                    sheets_part(d, f2, i2)
            except Exception as e:  # a crash also counts as detected
                f2.append('exception %r' % e)
            print('mutation %-12s -> %s' % (k, 'DETECTED' if f2 else 'MISSED'))
            ok &= bool(f2)
        if not ok:
            fails.append('selftest: a mutation was not detected')
    for i in info:
        print(i)
    for f in fails:
        print('FAIL', f)
    print('OK' if not fails else 'FAILED %d' % len(fails))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
