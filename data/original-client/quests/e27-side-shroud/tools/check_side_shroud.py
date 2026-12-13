"""side-shroud checker (stdlib only for the static part).
  python -I -B -X utf8 check_side_shroud.py [--dir <e27-side-shroud folder>] [--regen] [--selftest]
--regen    rebuilds into a temp folder with build_side_shroud.py (needs the local sheets) and compares every file byte for byte
--selftest copies the folder to a temp dir, applies mutations, and requires the static check to fail on each
Exit 0 only when every check passes."""
import re, sys, json, os, shutil, subprocess, tempfile, glob
from pathlib import Path
HERE = Path(__file__).resolve().parent

def repo_root():
    for p in [HERE] + list(HERE.parents):
        if (p / 'AGENTS.md').exists() and (p / 'data/story').exists():
            return p
    raise SystemExit('repo root not found')
REPO = repo_root()
TERR = {132: '格里達尼亞新街', 133: '格里達尼亞舊街', 183: '格里達尼亞新街', 148: '黑衣森林中央林區', 152: '黑衣森林東部林區', 153: '黑衣森林南部林區', 154: '黑衣森林北部林區', 204: '神勇隊司令室'}
CODES = {'B-EOBJ', 'B-EVENTITEM-DROP', 'B-EVENTITEM', 'B-KILL-UNBOUND', 'B-KILL-NAME', 'B-INSTANCE', 'B-LEVE', 'B-UNLOCK', 'B-EMOTE-STEP', 'B-LOCATION',
         'B-GC', 'B-RELIC-SYSTEM', 'B-QUESTLOCK', 'B-CLASSCAT1', 'B-PLACEMENT', 'B-NOSCENE'}
SERVED = set(['guild-join', 'scene-zone-move', 'hand-over', 'cutscene', 'quest-var-sync', 'quest-battle', 'event-abort-cleanup'])

def load(p):
    return json.load(open(p, encoding='utf-8'))

def check(folder):
    folder = Path(folder)
    fails = []
    n = [0]
    def ok(cond, msg):
        n[0] += 1
        if not cond:
            fails.append(msg)
    index = {q['id']: q for q in load(REPO / 'data/story/quests-index.json')['quests']}
    playable = {q['questId'] for q in load(REPO / 'data/original-client/quests/playable.json')['quests']}
    inv = load(folder / 'inventory.json'); reg = load(folder / 'register.json')
    files = {int(p.stem): load(p) for p in folder.glob('[0-9]*.json')}
    ok(len(files) == inv['counts']['inScope'], 'inventory inScope %s != files %s' % (inv['counts']['inScope'], len(files)))
    # selection rule recomputed from the index
    expect = {i for i, q in index.items() if q['expansion'] == '新生艾奧傑亞' and q['section'] == '支線任務' and q['issuer'] and q['issuer'].get('territoryId') in TERR and q['level'] <= 50}
    ok(set(files) == expect, 'file set differs from the selection rule: missing %s extra %s' % (sorted(expect - set(files))[:5], sorted(set(files) - expect)[:5]))
    ok(len(files) > 0, 'no files')
    for q, d in sorted(files.items()):
        t = 'quest %d: ' % q
        ok(d['schema'] == 'e27-side-quest/1' and d['questId'] == q, t + 'schema/id')
        ix = index.get(q)
        ok(ix is not None, t + 'id not in the quest index (invented id)')
        if ix is None:
            continue
        ok(d['name'] == ix['name'], t + 'name differs from the index (names must be verbatim TC)')
        ok(d['nameMatchesSheet'] is True, t + 'name does not match the Quest sheet row')
        ok(d['level'] <= 50 and d['level'] == ix['level'], t + 'level')
        ok(d['hub']['territoryId'] in TERR and TERR[d['hub']['territoryId']] == d['hub']['name'], t + 'hub territory')
        ok(d['hub']['issuer'] == ix['issuer']['name'], t + 'issuer name')
        ok(all(d['rewards']['crossCheckStoryFile'].values()), t + 'reward cross-check against the story file failed')
        ok(d['rewards']['gil'] >= 0 and d['rewards']['expFactor'] >= 0 and d['rewards']['expAmount'] >= 0, t + 'reward numbers')
        for it in d['rewards']['items'] + d['rewards']['optionalItems']:
            ok(bool(it['name']), t + 'reward item %s has no TC name' % it['itemId'])
        ok(d['selfServed'] == (len(d['blockers']) == 0), t + 'selfServed disagrees with blockers')
        for b in d['blockers']:
            ok(b['code'] in CODES and b['text'] and b['evidence'], t + 'bad blocker %s' % b.get('code'))
        ok(not d['unservedCapabilities'], t + 'unserved capability listed %s' % d['unservedCapabilities'])
        ok(set(d['capabilities']) <= SERVED, t + 'capability outside the served set')
        for e in d['enemies']:
            if e['status'] in ('bound', 'reference'):
                ok(bool(e['bindings']) and all(r['nameMatchesBinding'] and r['nameTC'] for r in e['bindings']), t + 'bound enemy without a verified sheet name')
            else:
                ok(any(b['code'] in ('B-KILL-UNBOUND', 'B-KILL-NAME') for b in d['blockers']), t + 'unbound enemy %s without a blocker' % e['param'])
            for c in e['questCandidates']:
                ok(c['matchesSheet'], t + 'candidate name differs from BNpcName sheet')
        for a in d['actors']:
            ok(a['placed'] or any(b['code'] == 'B-PLACEMENT' for b in d['blockers']), t + 'unplaced actor %s without blocker' % a['id'])
        if q in (66101, 66748):
            ok(not d['selfServed'] and any(b['code'] == 'B-PLACEMENT' for b in d['blockers']),
               t + 'placement needs live verification')
        if any(s['kind'] == 'eobj-interact' for s in d['steps']):
            ok(any(b['code'] == 'B-EOBJ' for b in d['blockers']), t + 'eobj step without B-EOBJ')
        ok(d['alreadyPlayable'] == (q in playable), t + 'alreadyPlayable flag')
        for p in d['requirements']['previous']:
            where = 'lane' if p['id'] in files else ('playable.json' if p['id'] in playable else 'other')
            ok(p['where'] == where, t + 'previous %s where' % p['id'])
    # A proposal is never a live index, including the older quests alias.
    ok(reg.get('register') == [] and reg.get('quests') == [], 'live register must be empty')
    ok(reg.get('registered') is False and reg.get('enabled') is False, 'live flags')
    ok(sorted(reg['servedCapabilities']) == sorted(SERVED), 'declared capabilities')
    for filename, pattern in [
        ('work/original-client-run/event_flow.py', r"SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}"),
        ('src/Reimagined.Runs/ClientQuests.cs', r"FrontServedCapabilities\s*=[^{]*\{([^}]*)\}")]:
        m = re.search(pattern, (REPO / filename).read_text('utf8'))
        ok(m and set(re.findall(r"[a-z]+(?:-[a-z]+)*", m[1])) == SERVED, 'capabilities: ' + filename)
    ok(sorted(r['questId'] for r in reg['proposedRegister']) == [65537, 65560, 65562, 65563, 65568, 65570, 65574, 65585, 65708, 65730, 65911, 66256, 66308, 66325, 66330, 66332, 66338, 66443, 66445, 66505, 66508, 66548, 66676, 67092], 'proposal scope changed')
    # register partition
    rq = {r['questId'] for r in reg['proposedRegister']}
    rb = {r['questId'] for r in reg['blocked']}
    rp = set(reg['alreadyPlayable'])
    ok(reg['defaultOff'] is True, 'register must be default off')
    ok(not (rq & rb) and not (rq & rp) and not (rb & rp), 'register lists overlap')
    ok(rq | rb | rp == set(files), 'register does not cover every quest exactly once')
    for r in reg['proposedRegister']:
        d = files.get(r['questId'])
        ok(d is not None and d['selfServed'] and not d['alreadyPlayable'], 'register quest %s is not self served' % r['questId'])
        ok(r['registerNow'] is False, 'register quest %s registerNow must be false' % r['questId'])
    for r in reg['blocked']:
        d = files.get(r['questId'])
        ok(d is not None and d['blockers'] and r['codes'] == sorted({b['code'] for b in d['blockers']}), 'register blocked %s codes' % r['questId'])
    # inventory consistency
    c = inv['counts']
    ok(c['selfServed'] == sum(d['selfServed'] for d in files.values()), 'counts.selfServed')
    ok(c['registered'] == 0 and c['proposed'] == len(reg['proposedRegister']) == len(rq), 'counts.registered / proposed')
    ok(c['alreadyPlayable'] == len(rp), 'counts.alreadyPlayable')
    ok(c['withBlockers'] == sum(1 for d in files.values() if d['blockers']), 'counts.withBlockers')
    hub_ids = {x['questId'] for g in inv['hubs'].values() for x in g['quests']}
    ok(hub_ids == set(files), 'hub groups do not cover the quests exactly')
    ok(sum(len(g['quests']) for g in inv['hubs'].values()) == len(files), 'hub groups duplicate a quest')
    out_ids = {x['questId'] for g in inv['outOfLane']['groups'].values() for x in g}
    ok(not (out_ids & set(files)), 'outOfLane overlaps the lane')
    ok(c['outOfLane'] == len(out_ids), 'counts.outOfLane')
    bc = {}
    for d in files.values():
        for b in d['blockers']:
            bc[b['code']] = bc.get(b['code'], 0) + 1
    ok(bc == inv['blockerCodeCounts'], 'blockerCodeCounts')
    return fails, n[0]

def regen_compare(folder):
    tmp = tempfile.mkdtemp(prefix='ss_regen_')
    try:
        r = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(HERE / 'build_side_shroud.py'), '--out-root', tmp, '--overlaps', str(Path(folder) / 'overlaps.json')],
                           capture_output=True, text=True, encoding='utf-8')
        if r.returncode:
            return ['regeneration failed: ' + r.stderr[-400:]]
        new = Path(tmp) / 'data/original-client/quests/e27-side-shroud'
        bad = []
        names = sorted(p.name for p in new.glob('*.json'))
        have = sorted(p.name for p in Path(folder).glob('*.json') if p.name != 'overlaps.json')
        if names != have:
            bad.append('file lists differ')
        for nme in names:
            if (new / nme).read_bytes().replace(b'\r\n', b'\n') != (Path(folder) / nme).read_bytes().replace(b'\r\n', b'\n'):
                bad.append('differs: ' + nme)
        return bad
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

def selftest(folder):
    tmp = Path(tempfile.mkdtemp(prefix='ss_mut_'))
    results = []
    try:
        def fresh():
            dst = tmp / 'f'
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(folder, dst, ignore=shutil.ignore_patterns('tools', '__pycache__'))
            return dst
        def edit(dst, name, fn):
            p = dst / name
            d = load(p); fn(d)
            p.write_text(json.dumps(d, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
        reg0 = load(Path(folder) / 'register.json')
        served_q = reg0['proposedRegister'][0]['questId']
        blocked_q = reg0['blocked'][0]['questId']
        muts = {
            'live register': lambda d: edit(d, 'register.json', lambda x: x['register'].append(x['proposedRegister'][0])),
            'legacy quests alias': lambda d: edit(d, 'register.json', lambda x: x['quests'].append(x['proposedRegister'][0])),
            'enabled': lambda d: edit(d, 'register.json', lambda x: x.update(enabled=True)),
            'capabilities drift': lambda d: edit(d, 'register.json', lambda x: x['servedCapabilities'].pop()),
            'registerNow true': lambda d: edit(d, 'register.json', lambda x: x['proposedRegister'][0].__setitem__('registerNow', True)),
            'register a blocked quest': lambda d: edit(d, 'register.json', lambda x: x['proposedRegister'].append(dict(x['proposedRegister'][0], questId=blocked_q))),
            'drop blockers of a blocked quest': lambda d: edit(d, f'{blocked_q}.json', lambda x: x.__setitem__('blockers', [])),
            'rename a quest': lambda d: edit(d, f'{served_q}.json', lambda x: x.__setitem__('name', x['name'] + 'X')),
            'invent an id': lambda d: (d / f'{served_q}.json').rename(d / '99999999.json') or edit(d, '99999999.json', lambda x: x.__setitem__('questId', 99999999)),
            'break reward cross-check': lambda d: edit(d, f'{served_q}.json', lambda x: x['rewards']['crossCheckStoryFile'].__setitem__('gil', False)),
            'unserved capability': lambda d: edit(d, f'{served_q}.json', lambda x: x.__setitem__('capabilities', ['eobj-interact'])),
            'default on': lambda d: edit(d, 'register.json', lambda x: x.__setitem__('defaultOff', False)),
            'wrong count': lambda d: edit(d, 'inventory.json', lambda x: x['counts'].__setitem__('selfServed', 0)),
        }
        for name, m in muts.items():
            dst = fresh()
            m(dst)
            f, _ = check(dst)
            results.append((name, bool(f)))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return results

if __name__ == '__main__':
    folder = Path(sys.argv[sys.argv.index('--dir') + 1]) if '--dir' in sys.argv else HERE.parent if (HERE.parent / 'register.json').exists() else REPO / 'data/original-client/quests/e27-side-shroud'
    fails, n = check(folder)
    print('static checks: %d run, %d failed' % (n, len(fails)))
    for f in fails[:40]:
        print('FAIL', f)
    rc = 1 if fails else 0
    if '--regen' in sys.argv:
        bad = regen_compare(folder)
        print('regeneration byte compare:', 'identical' if not bad else bad[:10])
        rc |= 1 if bad else 0
    if '--selftest' in sys.argv:
        for name, caught in selftest(folder):
            print('mutation %-34s %s' % (name, 'caught' if caught else 'MISSED'))
            rc |= 0 if caught else 1
    print('ALL PASS' if rc == 0 else 'FAILED')
    sys.exit(rc)
