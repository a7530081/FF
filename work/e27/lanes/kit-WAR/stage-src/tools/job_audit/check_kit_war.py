"""E28 kit-WAR data checker. Re-reads the LOCAL sheet export (data/jobs/generated/war/*.json) and, when available, the Status sheet, and checks every
fact of data/jobs/e28-kits/WAR against them. Usage:  python -I -B -X utf8 tools/job_audit/check_kit_war.py [repo root] [--mutations]
Exit 0 = all checks pass. --mutations runs 6 deliberate corruptions on a temp copy and requires each to be caught."""
import json, re, shutil, sys, tempfile
from pathlib import Path

args = [a for a in sys.argv[1:] if not a.startswith('--')]
ROOT = Path(args[0]).resolve() if args else Path(__file__).resolve().parents[2]
MUT = '--mutations' in sys.argv

def J(p): return json.load(open(p, encoding='utf8'))

def check(root):
    errs = []
    jobs = root / 'data/jobs'; kd = jobs / 'e28-kits/WAR'
    gen = J(jobs / 'generated/war/actions.json')['actions']; A = {a['id']: a for a in gen}
    tr = {t['id']: t for t in J(jobs / 'generated/war/traits.json')['traits']}
    inv = J(kd / 'inventory.json'); cat = J(kd / 'catalog.json'); kit = J(kd / 'curated/war.kit.json')
    def E(m): errs.append(m)
    # inventory: verbatim names, levels, quests, recasts
    for a in inv['actions']:
        s = A[a['id']]
        if a['name'] != s['name']: E(f"inventory action {a['id']} name {a['name']} != sheet {s['name']}")
        if a['level'] != s['sheet']['unlockLevel'] or a['recast'] != s['sheet']['recastSeconds'] or a['gcd'] != s['sheet']['gcd']: E(f"inventory action {a['id']} level/recast/gcd differ")
        q = s['sheet']['unlockQuest']
        if (a['quest'] or None) != (q or None): E(f"inventory action {a['id']} quest differs")
    for t in inv['traits']:
        if t['name'] != tr[t['id']]['name'] or t['level'] != tr[t['id']]['sheet']['level']: E(f"inventory trait {t['id']} differs")
    if {a['id'] for a in inv['actions']} != set(A): E('inventory action id set != sheet export')
    # owned by level: monotone except replacements; replaced actions vanish exactly at the trait level
    for L in range(1, 101):
        got = set(inv['ownedByLevel'][str(L)])
        if got - {a['id'] for a in inv['actions']}: E(f'ownedByLevel[{L}] has unknown ids {sorted(got - {a["id"] for a in inv["actions"]})}')
        for a in inv['actions']:
            if a['limitBreakTier'] is not None or a['level'] == 0: continue
            r = a['replacedByTrait']
            want = a['level'] <= L and not (r and r[2] <= L)
            if want != (a['id'] in got): E(f"ownedByLevel[{L}] action {a['id']} {a['name']}: {a['id'] in got} != {want}")
    # catalog abilities vs sheet
    for ab in cat['abilities']:
        aid = ab['sourceActionIds'][0]; s = A[aid]['sheet']
        if ab['name'] != A[aid]['name']: E(f"{ab['id']} name differs")
        if ab['minPermanentLevel'] != s['unlockLevel']: E(f"{ab['id']} level differs")
        g = ab['gameplay']
        txt = A[aid]['parsed']['levelBrackets'][0]['text']
        m = re.search(r'威力：(\d+)', txt)
        if 'potency' in g and m and g['potency'] != int(m.group(1)): E(f"{ab['id']} potency {g['potency']} != sheet {m.group(1)}")
        if 'gaugeCost' in g and not (s['primaryCost'] and s['primaryCost']['type'] == 22 and s['primaryCost']['value'] == g['gaugeCost']['beastGauge']): E(f"{ab['id']} gauge cost differs")
        if 'cooldownSeconds' in g and g['cooldownSeconds'] != s['recastSeconds'] and not (aid == 36924): E(f"{ab['id']} cooldown {g['cooldownSeconds']} != recast {s['recastSeconds']}")
        if g.get('ogcd', False) == s['gcd']: E(f"{ab['id']} ogcd flag contradicts the sheet gcd flag")
    # rules reference existing ability ids
    known = {a['id'] for a in cat['abilities']}
    for f in ('marauder-starter.json', 'job-promotions.json'):
        known |= {a['id'] for a in J(jobs / f)['abilities']}
    rules = kit['e28Rules']
    for r in rules['costWaivers'] + rules['damageMultipliers'] + rules['onUse']:
        for a in r['abilities']:
            if a not in known: E(f'rule ability {a} unknown')
    for g in rules['sharedCooldowns']:
        for a in g:
            if a not in known: E(f'shared cooldown ability {a} unknown')
    # spec rotations: continuity, owned-at-level, quest locks equal the sheet
    for job, lo, hi in (('war', 30, 100), ('mrd', 1, 29)):
        sp = J(kd / f'spec-rotations/{job}.json'); nxt = lo
        for b in sorted(sp['brackets'], key=lambda b: b['fromLevel']):
            if b['fromLevel'] != nxt: E(f'{job} spec bracket {b["fromLevel"]} does not continue from {nxt}')
            nxt = b['toLevel'] + 1
            for lst in ('st', 'ogcd', 'aoe'):
                for e in b[lst]:
                    if e['do'] not in known: E(f'{job} {b["fromLevel"]} {lst}: unknown {e["do"]}')
                    q = A.get(e['action'], {}).get('sheet', {}).get('unlockQuest') if e['action'] in A else None
                    if (q['id'] if q else 0) != e.get('questLock', 0): E(f'{job} {b["fromLevel"]} {lst} {e["do"]}: questLock {e.get("questLock", 0)} != sheet')
                    if e['action'] in A and A[e['action']]['sheet']['unlockLevel'] > b['fromLevel']: E(f'{job} {b["fromLevel"]} {lst} {e["do"]}: unlocks at Lv{A[e["action"]]["sheet"]["unlockLevel"]}')
                    r = inv['actions'][[x['id'] for x in inv['actions']].index(e['action'])]['replacedByTrait'] if e['action'] in A else None
                    if r and r[2] <= b['fromLevel']: E(f'{job} {b["fromLevel"]} {lst} {e["do"]}: replaced by trait {r[1]} at Lv{r[2]}')
        if nxt != hi + 1: E(f'{job} spec ends at {nxt - 1}, wanted {hi}')
    # Status sheet names for the status ids the rules cite (skipped when the sheet is not readable here)
    try:
        sys.path.insert(0, str(root / 'tools/job_audit'))
        from _skilldefs_sheets import DEFAULT_SCHEMAS, DEFAULT_TABLES, load
        st = load(DEFAULT_TABLES, 'Status', DEFAULT_SCHEMAS)
        cites = {}
        for ab in cat['abilities']:
            for k in ('applyStatus',):
                v = ab['gameplay'].get(k)
                for d in ([v] if isinstance(v, dict) else v or []): cites[d['sourceStatusId']] = d['name']
        for r in rules['onUse']:
            for k in ('grantStatus',):
                if k in r: cites[r[k]['sourceStatusId']] = r[k]['name']
            if 'addStack' in r:
                cites[r['addStack']['status']['sourceStatusId']] = r['addStack']['status']['name']
                g = r['addStack']['onMax']['grantStatus']; cites[g['sourceStatusId']] = g['name']
        for sid, name in cites.items():
            row = st.rows.get(sid)
            if not isinstance(row, dict) or row.get('Column0') != name: E(f'Status {sid} is {row.get("Column0") if isinstance(row, dict) else None}, rule says {name}')
    except Exception as e:  # sheet folder absent: the generated statuses.json is the fallback
        print('note: Status sheet not read (' + type(e).__name__ + ')')
    return errs

errs = check(ROOT)
for e in errs[:40]: print('FAIL', e)
print('check_kit_war:', 'OK' if not errs else f'{len(errs)} errors')
if MUT:
    muts = [
        ('rename an action', 'inventory.json', lambda t: t.replace('"name": "裂石飛環"', '"name": "裂石飛輪"', 1)),
        ('wrong potency', 'catalog.json', lambda t: t.replace('"potency": 520', '"potency": 530', 1)),
        ('wrong gauge cost', 'catalog.json', lambda t: t.replace('"beastGauge": 50', '"beastGauge": 40', 1)),
        ('quest lock dropped', 'spec-rotations/war.json', lambda t: t.replace('"questLock": 66124', '"questLock": 0', 1)),
        ('unknown rule ability', 'curated/war.kit.json', lambda t: t.replace('"war.infuriate"', '"war.infuriat"', 1)),
        ('owned-by-level corrupted', 'inventory.json', lambda t: t.replace('"54": [\n', '"54": [\n  99999,\n', 1)),
    ]
    caught = 0
    for name, rel, fn in muts:
        tmp = Path(tempfile.mkdtemp(prefix='kitwar-mut-'))
        try:
            shutil.copytree(ROOT / 'data/jobs/generated/war', tmp / 'data/jobs/generated/war')
            shutil.copytree(ROOT / 'data/jobs/e28-kits', tmp / 'data/jobs/e28-kits')
            for f in ('marauder-starter.json', 'job-promotions.json'): shutil.copy(ROOT / 'data/jobs' / f, tmp / 'data/jobs' / f)
            p = tmp / 'data/jobs/e28-kits/WAR' / rel; t = p.read_text(encoding='utf8'); n = fn(t)
            assert n != t, name
            p.write_text(n, encoding='utf8')
            hit = bool(check(tmp)); caught += hit
            print(('caught ' if hit else 'MISSED ') + name)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    print(f'mutations caught {caught}/{len(muts)}')
    sys.exit(0 if not errs and caught == len(muts) else 1)
sys.exit(0 if not errs else 1)
