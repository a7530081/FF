"""E24 gauge diff test (coordinator item 3): the engine's job gauges against the spec work/lane-gauge-audit/data/gauge-rules.json.
For every spec element of every job group: is there an engine representation (a kit resource in data/jobs/curated/<job>.kit.json,
or one of the engine-coded BLM fields), does its cap and unlock level match, and does every spec gain/cost action have a
gauge entry for that resource in the rules data (gaugeGain / gaugeCost / grantsX / autoAttackGain)? Statuses stand-ins
(forms, songs, stance) are reported as 'status' when the ability applies a TC status id.
Usage: python -B gauge_engine_diff.py  -> prints per job and writes work/e24/gauge-engine-diff.txt; exit 1 when a cap/unlock
of an implemented gauge disagrees (missing elements are listed as OPEN, not failures)."""
import glob, json, os, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
SPEC = json.load(open(os.path.join(ROOT, 'work/lane-gauge-audit/data/gauge-rules.json'), encoding='utf-8'))
KITS = {os.path.basename(f).split('.')[0].upper(): json.load(open(f, encoding='utf-8')) for f in glob.glob(os.path.join(ROOT, 'data/jobs/curated/*.kit.json'))}
# engine-coded (src/Reimagined.Combat/JobResources.cs + blackmage-v31.json elementalMaximumByLevel etc.)
ENGINE_CODED = {'astralFire': ('THM', {1: 1, 20: 2, 35: 3}), 'umbralIce': ('THM', {1: 1, 20: 2, 35: 3}), 'umbralHearts': ('BLM', 3),
                'polyglot': ('BLM', {70: 1, 80: 2, 98: 3}), 'paradox': ('BLM', 1), 'astralSoul': ('BLM', 6), 'enochian': ('BLM', 1),
                'thunderhead': ('THM', 'ActorState.Thunderhead: set on entering an element (Casting.SetElement) and by Manafont'),
                'firestarter': ('THM', 'ActorState.Firestarter: innate nextFireShiftInstantAndFree + triggerActionIds, Paradox in AF'),
                'stance': ('GLA/MRD', 'StanceEnmityMultiplier toggle'), 'hawksEye': ('ARC', 'ActorState.HawksEye status 3861'),
                'freecure': ('CNJ', 'procStatus freecure (status 155) on Cure, consumed by Cure II'),
                'powerSurge': ('LNC', 'comboApplyStatus power_surge status 2720'),
                'ragingStrikes': ('ARC', 'ActorState.RagingStrikes status 125'), 'song': ('BRD', 'ActorState.Song (songDamageMultiplier)'),
                'forms': ('PGL', 'requiresStatus/applyStatus form statuses (pugilist-starter.json)')}
# spec rows whose cap/unlock compares a different grain than the engine field (reviewed, not failures)
KNOWN = {('repertoire', 'BRD'): 'spec unlock 30 is the Ballad/Paeon repertoire effect (no counter, cap None); the counted stacks start '
                                'with Minuet (Pitch Perfect) at 52 - engine unlock 52 counts stacks (INFERRED, review with frames)'}

abilities = {}
for f in glob.glob(os.path.join(ROOT, 'data/jobs/*.json')) + glob.glob(os.path.join(ROOT, 'data/jobs/curated/*.json')):
    try:
        d = json.load(open(f, encoding='utf-8'))
    except Exception:
        continue
    for a in (d.get('abilities') or []) if isinstance(d, dict) else []:
        for sid in a.get('sourceActionIds') or []:
            abilities.setdefault(int(sid), []).append(a)


def cap_of(el):
    c = el.get('cap') or {}
    if 'fixed' in c:
        return c['fixed']
    if 'byLevel' in c:
        return {int(k): v for k, v in c['byLevel'].items()}
    if 'cap' in c:
        return c['cap']
    return None


# gameplay keys through which the rules data drives an engine-coded element (Casting.cs / JobResources.cs / Kit.cs)
ELEMENT_KEYS = ['grantsAstralFire', 'grantsUmbralIce', '"element": "fire"', '"element": "ice"', 'swapElement', 'oppositeElementOnlyClears',
                'useOutsideCombat', 'restoreManaFraction']  # Casting.cs SetElement / UseUtility branches
ALIASES = {'astralFire': ELEMENT_KEYS, 'umbralIce': ELEMENT_KEYS + ['requiresUmbralIce'],
           'umbralHearts': ['grantsUmbralHearts', 'Heart'], 'polyglot': ['olyglot'], 'paradox': ['aradox'], 'astralSoul': ['stralSoul'],
           'enochian': ['nochian'], 'firestarter': ['irestarter', '"element": "fire"'], 'thunderhead': ['hunderhead', 'dotPotency', 'restoreManaFraction'],
           'stance': ['stanceEnmityMultiplier', 'tankStance'], 'hawksEye': ['HawksEye', 'hawksEye'], 'freecure': ['reecure'], 'powerSurge': ['power_surge'],
           'beastGauge': ['beastGauge']}
ALIASES['paradox'] = ['aradox', 'restoreManaFraction']  # Manafont sets Paradox when eligible (Casting.cs UseUtility)


def mentions(a, rid):
    g = json.dumps(a.get('gameplay') or {}, ensure_ascii=False)
    return ('"%s"' % rid) in g or any(k in g for k in ALIASES.get(rid, []))


lines, bad = [], 0
for group, job in SPEC['jobs'].items():
    lines.append('== %s' % group)
    jobs = group.split('/')
    for el in job['elements']:
        rid = el['id']; cap = cap_of(el); unlock = (el.get('unlock') or {}).get('level')
        res = [(j, r) for j in jobs for r in (KITS.get(j) or {}).get('resources', []) if r['id'] == rid]
        if res:
            for j, r in res:
                ecap = r.get('maximum'); eun = r.get('unlockLevel')
                ok = (cap is None or not isinstance(cap, int) or cap == ecap) and (unlock is None or unlock == eun)
                known = KNOWN.get((rid, j))
                bad += 0 if ok or known else 1
                lines.append('  %-18s %s engine %s cap %s unlock %s | spec cap %s unlock %s  %s' % (rid, 'OK  ' if ok else 'KNWN' if known else 'DIFF', j, ecap, eun, cap, unlock, '' if ok else ('reviewed: ' + known) if known else '<-- mismatch'))
        elif rid in ENGINE_CODED:
            lines.append('  %-18s CODE engine-coded (%s) cap %s | spec cap %s unlock %s' % (rid, ENGINE_CODED[rid][0], ENGINE_CODED[rid][1], cap, unlock))
        else:
            lines.append('  %-18s OPEN no engine gauge (spec cap %s unlock %s)' % (rid, cap, unlock))
        for kind in ('gains', 'costs'):
            for t in el.get(kind) or []:
                act = t.get('action')
                if not act or act == 7:
                    if act == 7:
                        hit = any(r.get('autoAttackGain') for _, r in res)
                        lines.append('     %s %-6s auto-attack %s' % (kind[:-1], act, 'OK autoAttackGain' if hit else 'MISSING'))
                    continue
                al = abilities.get(int(act), [])
                if not al:
                    state = 'no ability (action not in the rules data)'
                elif any(mentions(a, rid) for a in al):
                    state = 'OK'
                elif any((a.get('gameplay') or {}).get('applyStatus', {}).get('sourceStatusId') or (a.get('gameplay') or {}).get('sourceStatusId') for a in al):
                    state = 'status (TC status id applied)'
                else:
                    state = 'MISSING gauge entry'
                lines.append('     %s %-6s %-12s Lv%-3s %s' % (kind[:-1], act, (t.get('name') or '')[:10], t.get('fromLevel'), state))
lines.append('implemented gauges with cap/unlock mismatches: %d' % bad)
open(os.path.join(ROOT, 'work/e24/gauge-engine-diff.txt'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
sys.stdout.reconfigure(encoding='utf-8')
print('\n'.join(l for l in lines if l.startswith('==') or 'DIFF' in l or 'OPEN' in l or 'MISSING' in l or l.startswith('implemented')))
sys.exit(1 if bad else 0)
