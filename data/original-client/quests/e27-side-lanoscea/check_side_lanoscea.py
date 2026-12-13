"""E27 lane side-lanoscea checker: validate data/original-client/quests/e27-side-lanoscea/ against local data (read-only).

Offline only. Uses repository Quest extracts, not raw EXD. Requires --defs and --repo-root.
Checks the original inventory, candidate membership, overlaps, gates, source fields, rewards,
EXP, prerequisite classification and local scene references. No runtime registration.
"""
import argparse, ast, json, re, sys
from pathlib import Path

# Freeze the reviewed candidate set. Static capability support is not permission to register quests.
EXPECTED_IDS = [65649, 65651, 65653, 65655, 65657, 65859, 65947, 66010, 66013, 66020, 66022, 66023, 66199, 66271, 66372, 66377, 66378, 66380, 66385, 66394, 66396, 66500, 66553, 66556, 66565, 66566, 66568, 66569, 66570, 66678, 66679, 66680, 66681, 66682, 66684, 66685, 66687, 66688, 69379]
EXPECTED_CAPS = ['cutscene', 'event-abort-cleanup', 'guild-join', 'hand-over', 'quest-battle', 'quest-var-sync', 'scene-zone-move']

def verify_snapshot(repo, reg, served, fail):
    front = (repo / "work/original-client-run/event_flow.py").read_text(encoding="utf8")
    declaration = re.search(r"(?m)^SUPPORTED_CAPABILITIES\s*=\s*(\{[^}]*\})", front)
    if not declaration or ast.literal_eval(declaration.group(1)) != set(EXPECTED_CAPS):
        fail("front capability snapshot drift")
    if served != set(EXPECTED_CAPS) or sorted(reg["servedCapabilities"]) != EXPECTED_CAPS:
        fail("rules or proposal capability snapshot drift")
    if reg.get("register") != [] or reg.get("quests", []) != []:
        fail("active registration is forbidden")
    if sorted(q["questId"] for q in reg["proposedRegister"]) != EXPECTED_IDS:
        fail("candidate set changed")

KINDS = {'side', 'side-feature', 'moogle-delivery', 'beast-tribe-daily', 'beast-tribe-story', 'seasonal-event', 'guild-join', 'grand-company', 'other'}


def jload(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def served_capabilities(repo):
    src = (Path(repo) / 'src' / 'Reimagined.Runs' / 'ClientQuests.cs').read_text(encoding='utf-8')
    m = re.search(r'FrontServedCapabilities\s*=\s*new HashSet<string>\([^)]*\)\s*\{([^}]*)\}', src)
    if not m:
        raise SystemExit('FrontServedCapabilities not found in ClientQuests.cs')
    return set(re.findall(r'"([^"]+)"', m.group(1)))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--defs', required=True)
    ap.add_argument('--repo-root', required=True)
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--no-sheets', action='store_true', help='compatibility option; always checks local extracts only')
    a = ap.parse_args(argv)
    defs, repo = Path(a.defs), Path(a.repo_root)
    errs, notes = [], []
    E = errs.append
    reg = jload(defs / 'register.json')
    if reg.get('schema') != 'e27-side-lanoscea-register/1':
        E('register schema %r' % reg.get('schema'))
    served = served_capabilities(repo)
    verify_snapshot(repo, reg, served, E)
    if reg['counts'].get('register') != 0:
        E('active register count must be zero')
    groups = {k: [e['questId'] for e in reg[k]] for k in ('proposedRegister', 'conditional', 'closed')}
    cross = [e['questId'] for e in reg['crossLane']]
    allids = [i for k in groups for i in groups[k]] + cross
    if len(allids) != len(set(allids)):
        E('an id appears in more than one of register/conditional/closed/crossLane')
    for k in groups:
        if len(groups[k]) != reg['counts'][k]:
            E('counts.%s %d != %d entries' % (k, reg['counts'][k], len(groups[k])))
    if reg['counts']['inventory'] != len(allids):
        E('counts.inventory %d != %d' % (reg['counts']['inventory'], len(allids)))
    files = {int(p.stem) for p in defs.glob('*.json') if p.stem.isdigit()}
    if files != {i for k in groups for i in groups[k]}:
        E('definition files differ from register+conditional+closed ids: extra %s missing %s' % (sorted(files - {i for k in groups for i in groups[k]}), sorted({i for k in groups for i in groups[k]} - files)))
    for i in cross:
        if i in files:
            E('%d is crossLane but has a definition file' % i)
    hubs_ids = [i for h in reg['hubs'].values() for i in h['ids']]
    if sorted(hubs_ids) != sorted(allids):
        E('hubs do not partition the inventory')
    # predicate
    idx = {q['id']: q for q in jload(repo / 'data/story/quests-index.json')['quests']}
    terr = {int(k) for k in reg['predicate']['territories']}
    playable = {x['questId'] for x in jload(repo / 'data/original-client/quests/playable.json')['quests']}
    e25d = {x['questId']: x for x in jload(repo / 'data/original-client/quests/definitions-e25d.json')['quests']}
    pred = {q['id'] for q in idx.values() if q['issuer']['territoryId'] in terr and q['level'] <= 50 and not q['inMsq'] and q['section'] != '職業任務'}
    pred = {i for i in pred if i not in playable and i not in e25d}
    if set(allids) != pred:
        E('inventory != predicate: extra %s missing %s' % (sorted(set(allids) - pred)[:10], sorted(pred - set(allids))[:10]))
    # Inspect live manifests, not patch text, historical output trees or other tools.
    for manifest in (repo / 'data/original-client/quests').glob('e27-*/register.json'):
        if manifest.parent.name == 'e27-side-lanoscea':
            continue
        other = jload(manifest)
        for key in ('quests', 'proposedRegister', 'proposedRegister'):
            for row in other.get(key, []) or []:
                if isinstance(row, dict) and row.get('questId') in EXPECTED_IDS:
                    E('candidate overlap %s in %s' % (row['questId'], manifest.parent.name))
    exp_t = jload(repo / 'data/original-client/quests/quest-exp.json')
    docs = {i: jload(defs / ('%d.json' % i)) for i in sorted(files)}
    for i in [i for i, d in docs.items() if 'e27SideLanoscea' not in d or 'rewardsSheet' not in d.get('e27SideLanoscea', {})]:
        E('%d: not a lane definition (no e27SideLanoscea block)' % i)
        del docs[i]
    status_of = {i: k for k in groups for i in groups[k]}
    for i, d in docs.items():
        x = d['e27SideLanoscea']
        tag = '%d %s' % (i, d.get('name'))
        st = status_of[i]
        if x['status'] != st:
            E('%s: status %s != register group %s' % (tag, x['status'], st))
        if x['kind'] not in KINDS:
            E('%s: unknown kind %s' % (tag, x['kind']))
        if d['questId'] != i:
            E('%s: questId mismatch' % tag)
        if q := idx.get(i):
            if q['name'] != d['name'] or q['level'] != d['level'] or q['issuer']['territoryId'] != x['hub']['territoryId'] or q['issuer']['territoryName'] != x['hub']['territoryName']:
                E('%s: name/level/hub differs from quests-index' % tag)
        else:
            E('%s: not in quests-index' % tag)
        # exp
        rw = x['rewardsSheet']
        lv = max(1, min(60, d['level'])) - 1
        want_exp = rw['expFactor'] * exp_t['scaledQuestXp'][lv] * exp_t['questExpModifier'][lv] // 100
        if rw['expOriginal'] != want_exp or d['rewards']['expAmount'] != want_exp:
            E('%s: expOriginal %s != %s' % (tag, rw['expOriginal'], want_exp))
        if not rw['expOriginalLabel'].startswith('INFERRED') or not rw['expFactorLabel'].startswith('MEASURED'):
            E('%s: exp labels' % tag)
        if d['rewards']['gil'] != rw['gil'] or d['rewards']['expFactor'] != rw['expFactor']:
            E('%s: rewards block differs from rewardsSheet' % tag)
        source = jload(repo / 'data/story/quests/quests' / f'{i}.json')
        if (source['id'], source['name'], source['nativeId'], source['requirements']['classJobLevel']) != (i, d['name'], d['nativeId'], d['level']):
            E(f'{tag}: source identity mismatch')
        if (source.get('placeName') or {}).get('name') != x['hub']['placeName']:
            E(f'{tag}: placeName mismatch')
        issuer = d.get('issuer') or {}
        ref = source.get('issuer') or {}
        if issuer.get('enpcBaseId') not in (None, ref.get('id')) or (issuer.get('name') and issuer['name'] != ref.get('name')):
            E(f'{tag}: issuer mismatch')
        if (rw['gil'], rw['expFactor']) != (source['rewards']['gil'], source['rewards']['expFactor']):
            E(f'{tag}: reward mismatch')
        for key in ('items', 'optionalItems'):
            def items(r):
                return [(a['itemId'], a['count'], a['name']) for a in r[key]]
            if items(rw) != items(source['rewards']):
                E(f'{tag}: {key} mismatch')
        names = {(n['bnpcNameId'], n['name']) for enemy in source['enemies'] for n in enemy.get('bnpcNameCandidates', [])}
        for step in d.get('steps', []):
            for kill in step.get('kills', []):
                if kill.get('bnpcNameId') and (kill['bnpcNameId'], kill.get('name')) not in names:
                    E(f'{tag}: kill name missing from local candidates')
        # status rules
        blockers = x['blockers']
        caps = set(d.get('capabilities', []))
        if st == 'proposedRegister':
            if blockers or d.get('gates'):
                E('%s: register entry has blockers/gates' % tag)
            if not caps <= served:
                E('%s: register capabilities %s outside served %s' % (tag, sorted(caps), sorted(served)))
            if x['kind'] not in ('side', 'side-feature'):
                E('%s: register kind %s' % (tag, x['kind']))
            if i in playable or i in e25d:
                E('%s: already in playable/e25d' % tag)
        else:
            if not blockers:
                E('%s: %s without blockers' % (tag, st))
            if st == 'conditional' and not d.get('gates'):
                E('%s: conditional without gates' % tag)
            if st == 'closed' and not d.get('gates') and not blockers:
                E('%s: closed without gates' % tag)
        if st != 'closed':
            smf = d.get('sceneMapFile') or ''
            sp = defs / 'scenes' / ('%d.json' % i)
            if smf != 'e27-side-lanoscea/scenes/%d.json' % i or not sp.exists():
                E('%s: scene map missing (%s)' % (tag, smf))
            elif jload(sp).get('questId') != i:
                E('%s: scene map questId' % tag)
            if st == 'proposedRegister' and not d['steps']:
                E('%s: no steps' % tag)
        elif (defs / 'scenes' / ('%d.json' % i)).exists():
            E('%s: closed quest ships a scene map' % tag)
        # previous
        for p in x['previous']:
            if p['questId'] in playable: w = 'playable.json'
            elif p['questId'] in e25d: w = 'defined-e25d-not-playable'
            elif p['questId'] in idx and p['questId'] in set(allids): w = 'this-lane'
            elif p['questId'] in idx: w = 'outside (%s; %s)' % (idx[p['questId']]['section'], idx[p['questId']]['genre'])
            else: w = 'unknown'
            if w != p['where']:
                E('%s: previous %s where %r != %r' % (tag, p['questId'], p['where'], w))
        if [p['questId'] for p in x['previous']] != idx[i]['previousQuests']:
            E('%s: previous list differs from quests-index' % tag)
    for e in reg['proposedRegister']:
        if e['questId'] in docs and e['capabilities'] != docs[e['questId']]['capabilities']:
            E('candidate capability mismatch %d' % e['questId'])
        if e['file'] != 'e27-side-lanoscea/%d.json' % e['questId'] or not (defs / ('%d.json' % e['questId'])).exists():
            E('register entry %d file' % e['questId'])
    out = dict(errors=errs, notes=notes, counts=reg['counts'], sheets=False)
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=1))
    else:
        print('side-lanoscea check: %d errors, %d notes, counts %s, sheets=%s' % (len(errs), len(notes), reg['counts'], False))
        for e in errs[:60]:
            print('ERROR', e)
        for n in notes[:30]:
            print('NOTE', n)
    return 1 if errs else 0


if __name__ == '__main__':
    sys.exit(main())
