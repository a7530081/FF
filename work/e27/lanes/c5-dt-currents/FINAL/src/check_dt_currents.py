"""Checker + offline replay for e27-dt-currents/dt-currents.json (Dawntrail aether currents).
Run from the repo root:  python -I -B -X utf8 data/original-client/e27-dt-currents/check_dt_currents.py [--no-sheets]
1. structure; 2. re-derivation from the local TC sheets (skipped with --no-sheets or when tools/store/exdio or the sheets are absent);
3. optional comparison with Codex native.json (clue only, skipped when absent); 4. offline replay of the per-zone unlock rule + mutation self-tests.
The rule replayed here is a PROPOSAL (all quest currents completed AND all field currents attuned in the same zone); the original client's real condition is OPEN.
Nothing here ran in the client."""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DATA = json.loads((HERE / 'dt-currents.json').read_text(encoding='utf8'))
EXPECT = {1187: 'Urqopacha', 1188: 'Kozama\'uka', 1189: 'Yak T\'el', 1190: 'Shaaloani', 1191: 'Heritage Found', 1192: 'Living Memory'}  # English only for reading; TC names come from the data
fails = []
CODEX_SEEN = E17_SEEN = False
def need(c, m):
    if not c: fails.append(m)

def zone_flight_open(zone, done_quests, attuned):
    """zone: entry of DATA['zones']; done_quests/attuned: sets of ids already held by the character. Same-zone ids only."""
    qs = {c['quest'] for c in zone['currents'] if c['kind'] == 'quest'}
    fs = {c['current'] for c in zone['currents'] if c['kind'] == 'field'}
    return qs <= set(done_quests) and fs <= set(attuned)

def structure(d):
    zs = d['zones']
    need(len(zs) == 6, 'zone count')
    need({z['territory'] for z in zs} == set(EXPECT), 'territory set')
    seen, qseen = set(), set()
    for z in zs:
        need(z['name'] and z['questCurrents'] == 5 and z['fieldCurrents'] == 10, 'counts %s' % z['territory'])
        need(z['mountAllowed'], 'mountAllowed %s' % z['territory'])
        for c in z['currents']:
            need(c['current'] not in seen, 'dup current %s' % c['current']); seen.add(c['current'])
            need(c['bit'] == c['current'] - d['bitBase'] and c['bit'] >= 0, 'bit %s' % c['current'])
            if c['kind'] == 'quest':
                need(c['quest'] not in qseen and c['questName'], 'quest %s' % c['quest']); qseen.add(c['quest'])
            else:
                need(c['levelType'] == 45 and len(c['position']) == 3 and c['eobj'] > 2000000, 'field %s' % c['current'])
    need(len(seen) == 90 and len(qseen) == 30, 'totals')

def sheets(d):
    sys.path.insert(0, str(ROOT / 'tools/store'))
    try:
        from exdio import EXD, Exh, load_page, read_col
        import hashlib
    except Exception as e:
        print('sheets skipped:', e); return False
    def scan(n, cols):
        h = Exh(n)
        for s, _ in h.pages:
            for k, _o, _s, _sub, b in load_page(n, s)[3]:
                yield k, [read_col(h, b, i) for i in cols]
    for n, v in d['sheetHeaders'].items():
        need(hashlib.sha256((Path(EXD) / (n + '.exh')).read_bytes()).hexdigest() == v, 'header hash ' + n)
    comp = dict(scan('AetherCurrentCompFlgSet', list(range(16)))); cur = {k: v[0] for k, v in scan('AetherCurrent', [0])}
    tt = dict(scan('TerritoryType', [29, 32])); quest = {k: v[0] for k, v in scan('Quest', [0])}
    eo = {}
    for k, (x,) in scan('EObj', [9]): eo.setdefault(x, []).append(k)
    for z in d['zones']:
        row = comp[z['compFlgSet']]
        need(row[0] == z['territory'] and tt[row[0]] == [5, z['compFlgSet']], 'set->territory %s' % z['territory'])
        need([c['current'] for c in z['currents']] == [c for c in row[1:] if c], 'slot members %s' % z['territory'])
        need([i for i, c in enumerate(row[1:]) if c] == [c['slot'] for c in z['currents']], 'slots %s' % z['territory'])
        for c in z['currents']:
            q = cur[c['current']]
            if c['kind'] == 'quest': need(q == c['quest'] and quest[q] == c['questName'], 'quest %s' % c['current'])
            else: need(q == 0 and eo[c['current']] == [c['eobj']], 'eobj %s' % c['current'])
    g = d.get('mountGate') or {}
    need(g.get('sameNameQuests') == sorted(k for k, v in quest.items() if v and v == quest.get(g.get('sheetQuest'))) and quest.get(g.get('sheetQuest')) == g.get('sheetQuestName'), 'mountGate names vs Quest sheet')
    lv = {}
    objs = {c['eobj'] for z in d['zones'] for c in z['currents'] if c['kind'] == 'field'}
    for k, (zz, t, o, x, y, w) in scan('Level', [9, 5, 6, 0, 1, 2]):
        if o in objs: lv.setdefault((zz, o), []).append((k, t, [round(x, 3), round(y, 3), round(w, 3)]))
    for z in d['zones']:
        for c in z['currents']:
            if c['kind'] == 'field': need(lv.get((z['territory'], c['eobj'])) == [(c['level'], 45, c['position'])], 'level %s' % c['current'])
    return True

def codex(d):
    p = ROOT / 'work/codex/expansion-handoff/flight-currents/native.json'
    if not p.exists(): print('codex native.json absent: comparison skipped'); return
    global CODEX_SEEN; CODEX_SEEN = True
    n = json.loads(p.read_text(encoding='utf8'))['zones']
    n = {z['zone']: z for z in n if z.get('exVersion') == 5}
    need(set(n) == {z['territory'] for z in d['zones']}, 'codex zone set')
    for z in d['zones']:
        cz = n.get(z['territory'])
        if not cz: continue
        a = [(c['current'], c.get('quest', 0), c.get('eobj'), c.get('level')) for c in z['currents']]
        b = [(c['current'], c['quest'], c.get('eobj'), c.get('level')) for c in cz['currents']]
        need([(x[0], x[1] or 0, x[2], x[3]) for x in a] == [(x[0], x[1] or 0, x[2], x[3]) for x in b], 'codex differs %s' % z['territory'])

def repo_sets(d):
    """existing repo data agrees: data/original-client/travel/flight-e17.json sets 26-31 list the same current rows in slot order."""
    p = ROOT / 'data/original-client/travel/flight-e17.json'
    if not p.exists(): print('flight-e17.json absent: comparison skipped'); return
    global E17_SEEN; E17_SEEN = True
    sets = json.loads(p.read_text(encoding='utf8'))['sets']
    for z in d['zones']:
        s = sets.get(str(z['compFlgSet']))
        need(s is not None and s['owner'] == z['territory'] and s['currents'] == [c['current'] for c in z['currents']], 'flight-e17 set %s' % z['compFlgSet'])
    need(d['mountFlyingConditionQuestByRow'].get('2') == 66060, 'mount flying condition row 2')
    # mount gate record (FINAL): the measured sheet quest is outside the MSQ chain, its same-name successor 70058 is inside
    g = d.get('mountGate') or {}
    cp = ROOT / 'data/story/msq/chain.json'
    need(g.get('sheetQuest') == d['mountFlyingConditionQuestByRow'].get('2') and 70058 in g.get('sameNameQuests', []), 'mountGate record')
    need('PROPOSAL' in g.get('proposal', ''), 'mountGate proposal must stay labelled PROPOSAL')
    if cp.exists():
        chain = {q['id'] for q in json.loads(cp.read_text(encoding='utf8'))['quests']}
        need(g.get('sheetQuestInMsqChain') == (66060 in chain) and g.get('sameNameInMsqChain') == [k for k in g.get('sameNameQuests', []) if k in chain], 'mountGate chain membership')

def replay(d):
    for z in d['zones']:
        qs = {c['quest'] for c in z['currents'] if c['kind'] == 'quest'}; fs = {c['current'] for c in z['currents'] if c['kind'] == 'field'}
        need(zone_flight_open(z, qs, fs), 'all done opens %s' % z['territory'])
        need(not zone_flight_open(z, set(), set()), 'nothing done stays closed')
        for q in qs: need(not zone_flight_open(z, qs - {q}, fs), 'missing quest %s' % q)
        for f in fs: need(not zone_flight_open(z, qs, fs - {f}), 'missing field %s' % f)
        for o in d['zones']:
            if o is not z:  # other zones' progress never substitutes
                oq = {c['quest'] for c in o['currents'] if c['kind'] == 'quest'}; of = {c['current'] for c in o['currents'] if c['kind'] == 'field'}
                need(not zone_flight_open(z, oq, of), 'foreign progress %s<-%s' % (z['territory'], o['territory']))
    return 6 * (2 + 15) + 6 * 5

def mutation(d):
    import copy
    def broken(f):
        m = copy.deepcopy(d); f(m); before = len(fails); structure(m); r = len(fails) > before; del fails[before:]; return r
    need(broken(lambda m: m['zones'][0]['currents'].pop()), 'mutation: dropped current undetected')
    need(broken(lambda m: m['zones'][1]['currents'][0].update(current=m['zones'][2]['currents'][0]['current'])), 'mutation: duplicate undetected')
    need(broken(lambda m: m['zones'].pop()), 'mutation: dropped zone undetected')

if __name__ == '__main__':
    structure(DATA); n = replay(DATA); mutation(DATA); codex(DATA); repo_sets(DATA)
    ok = sheets(DATA) if '--no-sheets' not in sys.argv else False
    print('replay cases', n, 'sheets', ok, 'codex', CODEX_SEEN, 'flight-e17', E17_SEEN, 'fails', len(fails))
    for f in fails: print('FAIL', f)
    sys.exit(1 if fails else 0)
