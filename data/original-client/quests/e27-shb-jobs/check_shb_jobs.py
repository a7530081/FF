"""Checker for data/original-client/quests/e27-shb-jobs (lane c5-shb-jobs). Read-only; writes nothing in the repo.

Usage: python -I -B -X utf8 check_shb_jobs.py [--root REPO] [--data DIR] [--exd EXD] [--selftest]
  --root  repository root (default: the folder four levels above this file, i.e. data/original-client/quests/e27-shb-jobs -> root)
  --data  folder holding the quest files (default: the folder of this file)
  --exd   read-only TC sheet export (default: <root>/../FINAL FANTASY XIV TC/素材提取/named_tables/exd)
  --selftest  copy the data to a temporary folder, apply 8 mutations and require each to be caught
Exit 0 = no problem. Exit 1 = a check failed. Exit 2 = a source is missing (the check could not run).
Facts re-derived from the sheets: Quest name, level, previous quests, expansion, journal genre, issuer/receiver ENpcResident names. Everything else is checked for
consistency with those and with ClientQuests.cs (served capabilities, ClassJobIds). No client behaviour is asserted by this checker.
"""
import argparse
import copy
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ALLOWED_KINDS = {'job-not-modelled', 'role-category-open', 'territory-not-served', 'unserved-capability', 'placement-not-exact', 'scene-dispatch-open',
                 'scene-dispatch-inferred', 'enemy-name-open', 'prerequisite-unreachable', 'prerequisite-in-lane', 'limited-job', 'quest-battle'}
ROLE_GENRES = {214, 215, 216, 217}
EXPANSION = 3


def load(p):
    with open(p, encoding='utf-8-sig') as f:
        return json.load(f)


def run(root, data, exd, fails):
    def bad(msg):
        fails.append(msg)

    sys.path.insert(0, str(root / 'tools' / 'story'))
    import _msq_schema as sheets
    layout = load(root / 'tools' / 'story' / 'tc-layout.json')['sheets']['Quest']
    if hashlib.sha256((exd / 'Quest.exh').read_bytes()).hexdigest() != layout['headerSha256']:
        bad('Quest.exh differs from tools/story/tc-layout.json (layout pinned)')
        return
    physical = {(k, o): n for n, k, o, _ in sheets.named_columns(exd, 'Quest', None)[1]}
    col = {physical[tuple(v)]: k for k, v in layout['fields'].items()}
    sheets.MISSING_PAGES.clear()
    quest = {i: {col[c]: v for c, v in r.items() if c in col} for i, r in sheets.read(exd, 'Quest', want=set(col)).items()}
    enpc = sheets.read(exd, 'ENpcResident', want={'Column0'})
    qbs = sheets.read(exd, 'QuestBattle', want={'Column0'})
    sys.path.insert(0, str(root / 'tools' / 'job_audit'))
    from local_excel import read_sheet
    act = read_sheet(exd, 'Action', root / 'tools' / 'job_audit' / 'schemas').rows
    assert not sheets.MISSING_PAGES

    # served capabilities and ClassJobIds from the host source (the same lines the builder read)
    cs = (root / 'src' / 'Reimagined.Runs' / 'ClientQuests.cs').read_text(encoding='utf-8-sig')
    served = set(re.findall(r'"([^"]+)"', next(l for l in cs.splitlines() if ' FrontServedCapabilities = ' in l)))
    import ast
    front_src = (Path(root) / 'work/original-client-run/event_flow.py').read_text('utf-8-sig')
    tokens = next(l.split('=', 1)[1].strip() for l in front_src.splitlines() if l.startswith('SUPPORTED_CAPABILITIES ='))
    if served != ast.literal_eval(tokens) or len(served) != 7:
        bad('front and host must agree on seven supported capability tokens')

    if 'ClassJobIds => DohEnabled ? AllClassIds : CombatClassIds;' not in cs:
        bad('expected CombatClassIds as the default host dictionary')
    m = re.search(r'CombatClassIds = new Dictionary<string, int>\s*\{(.*?)\};', cs, re.S)
    classjobs = {k: int(v) for k, v in re.findall(r'\["([A-Z]+)"\]\s*=\s*(\d+)', m.group(1))}

    job_genres = set()
    for f in (root / 'data' / 'story' / 'jobquests').glob('*.json'):
        if f.name != 'index.json':
            for g in load(f)['classJob']['genres']:
                job_genres.add(g['id'])
    expect = {i for i, q in quest.items() if q['Expansion'] == EXPANSION and (q['JournalGenre'] in job_genres or q['JournalGenre'] in ROLE_GENRES)}

    reg = load(data / 'register.json')
    inv = load(data / 'inventory.json')
    files = {int(p.stem) for p in data.glob('*.json') if p.stem.isdigit()}
    if files != expect:
        bad('quest file set differs from the sheet: missing %s extra %s' % (sorted(expect - files), sorted(files - expect)))
    if set(inv['ids']) != files:
        bad('inventory ids differ from the quest files')
    if reg.get('registered') or reg.get('enabled') or reg.get('live'):
        bad('register.json must be inert (registered/enabled/live false)')
    if set(reg['servedCapabilities']) != served:
        bad('register servedCapabilities %s differs from ClientQuests.cs %s' % (reg['servedCapabilities'], sorted(served)))
    if reg['classJobIdsInHost'] != classjobs:
        bad('register classJobIdsInHost differs from ClientQuests.cs')
    shb = files
    reg_ids = []
    for qid in sorted(files):
        d = load(data / ('%d.json' % qid))
        t = 'quest %d: ' % qid
        qs = quest.get(qid)
        if qs is None:
            bad(t + 'not in the Quest sheet')
            continue
        if d.get('registered') is not False or d.get('enabled') is not False:
            bad(t + 'definition draft must carry registered=false, enabled=false')
        if d['questId'] != qid or d['name'] != qs['Name']:
            bad(t + 'name %r differs from the Quest sheet %r' % (d['name'], qs['Name']))
        if d['level'] != qs['ClassJobLevel.0']:
            bad(t + 'level %s differs from sheet %s' % (d['level'], qs['ClassJobLevel.0']))
        prev = [qs['PreviousQuest.%d' % j] for j in range(3) if qs['PreviousQuest.%d' % j]]
        if d['requirements']['previous'] != prev:
            bad(t + 'previous %s differs from sheet %s' % (d['requirements']['previous'], prev))
        if qs['Expansion'] != EXPANSION:
            bad(t + 'sheet Expansion %s is not %d' % (qs['Expansion'], EXPANSION))
        for side in ('issuer', 'receiver'):
            n = d[side]
            if n['id'] not in enpc or enpc[n['id']]['Column0'] != n['name']:
                bad(t + '%s %s %r is not the ENpcResident name' % (side, n['id'], n['name']))
            if n['territory'] is not None and n['exactInstance'] != _exact(root, n['territory'], n['id'], n['levelRow']):
                bad(t + '%s exactInstance flag differs from data/original-client/npcs' % side)
        # kills: no invented BNpcName; a bound id would need a sheet name (none bound in this lane)
        for k in d['kills']:
            if k.get('bnpcNameId') is not None:
                bad(t + 'kill %s carries a bnpcNameId %s: this lane binds none (names are OPEN); verify against BNpcName before accepting' % (k['instruction'], k['bnpcNameId']))
            if k.get('status') != 'unresolved':
                bad(t + 'kill %s status %r: expected unresolved (data/story/quests/enemy-bindings.json)' % (k['instruction'], k.get('status')))
        for qb in d['questBattles']:
            row = qbs.get(qb['questBattleId'])
            if (row['Column0'] if row else None) != (qb['sheetRow'] or {}).get('linkedQuest'):
                bad(t + 'quest battle %s sheetRow differs from the QuestBattle sheet' % qb['questBattleId'])
            if row is None and not any('has NO row in the QuestBattle sheet' in b and str(qb['questBattleId']) in b for b in d['e27']['blockers']):
                bad(t + 'quest battle %s without a sheet row must be a labelled blocker' % qb['questBattleId'])
        text_all = ' '.join(x['text'] for st in d['steps'] for x in st['todos'])
        for u in d['actionUse']:
            if u['actionName'] not in text_all or not u['actionIds'] or any(act.get(i, {}).get('Name') != u['actionName'] for i in u['actionIds']):
                bad(t + 'actionUse %r is not backed by the ToDo text and the Action sheet' % u['actionName'])
        if bool(d['actionUse']) != ('use-action' in d['capabilities']):
            bad(t + 'use-action capability disagrees with actionUse')
        for c in d['e27']['codexClues']:
            ok = None
            if c['source'] == 'job-objectives':
                ok = act.get(c['actionId'], {}).get('Name') == c['actionName'] and c['actionName'] in text_all
            elif c['source'] == 'job-battle-steps':
                row = qbs.get(c['questBattleId'])
                ok = bool(row) and row['Column0'] == qid and any(q['questBattleId'] == c['questBattleId'] for q in d['questBattles'])
            elif c['source'] == 'job-item-steps':
                ok = all(tg['name'] and enpc.get(tg['id'], {}).get('Column0') == tg['name'] for tg in c['targets'])
            if ok is not None and c['verifiedLocally'] != ok:
                bad(t + 'codex clue %s seq %s verifiedLocally=%s but re-derived %s' % (c['source'], c['seq'], c['verifiedLocally'], ok))
        # capabilities
        caps = set(d['capabilities'])
        if 'quest-battle' in caps and 'quest-battle' not in d['e27']['blockerKinds']:
            bad(t + 'missing independent quest-battle blocker')
        closed = sorted(caps - served)
        if closed != d['e27']['closedCapabilities']:
            bad(t + 'closedCapabilities %s != capabilities minus served %s' % (d['e27']['closedCapabilities'], closed))
        if d['questBattles'] and 'quest-battle' not in caps:
            bad(t + 'quest battle listed but capability missing')
        if d['instanceContent'] and 'instance-duty' not in caps:
            bad(t + 'instance content listed but capability missing')
        for kind in d['e27']['blockerKinds']:
            if kind not in ALLOWED_KINDS:
                bad(t + 'unknown blocker kind %s' % kind)
        if len(d['e27']['blockers']) < len(d['e27']['blockerKinds']):
            bad(t + 'fewer blocker texts than kinds')
        if 'unserved-capability' in d['e27']['blockerKinds'] and not closed:
            bad(t + 'blocker unserved-capability without a closed capability')
        if closed and 'unserved-capability' not in d['e27']['blockerKinds']:
            bad(t + 'closed capability %s without the blocker kind' % closed)
        if not d['e27']['blockers']:
            reg_ids.append(qid)
        job = d['job']
        if not job.startswith('ROLE') and job not in classjobs and 'job-not-modelled' not in d['e27']['blockerKinds']:
            bad(t + 'job %s is not in ClassJobIds but the blocker is missing' % job)
        if job.startswith('ROLE') and qs['JournalGenre'] not in ROLE_GENRES:
            bad(t + 'role tag on a non-role genre')
        if not d['sceneMap']['complete'] and 'scene-dispatch-open' not in d['e27']['blockerKinds']:
            bad(t + 'scene map incomplete without scene-dispatch-open')
        if d['sceneMap']['complete'] and d['sceneMap']['basis'] == 'inferred-order' and 'scene-dispatch-inferred' not in d['e27']['blockerKinds']:
            bad(t + 'inferred-order scene map without the blocker')
        for pq in d['requirements']['previous']:
            if pq in shb and 'prerequisite-in-lane' not in d['e27']['blockerKinds']:
                bad(t + 'prerequisite %d is inside the lane but no prerequisite-in-lane blocker' % pq)
        for tid in d['territories']:
            has = (root / 'data' / 'original-client' / 'npcs' / ('%d.json' % tid)).is_file()
            if (not has) != any(('territory without NPC data' in b and str(tid) in b) for b in d['e27']['blockers']):
                bad(t + 'territory %d NPC-data flag disagrees with the blockers' % tid)
        if d['e27']['conditional'] and d['e27']['blockers'] == []:
            bad(t + 'conditional but nothing blocks it')
    if sorted(reg['register']) != sorted(reg_ids):
        bad('register.register %s differs from quests without any blocker %s' % (reg['register'], reg_ids))
    for qid in reg['register']:
        d = load(data / ('%d.json' % qid))
        if d['e27']['closedCapabilities'] or d['questBattles'] or d['instanceContent']:
            bad('register lists %d which needs a closed capability' % qid)
    fixable = {'job-not-modelled', 'role-category-open', 'scene-dispatch-inferred', 'scene-dispatch-open', 'prerequisite-in-lane', 'prerequisite-unreachable'}
    kinds_by = {qid: set(load(data / ('%d.json' % qid))['e27']['blockerKinds']) for qid in files}
    if sorted(reg['needsChange']) != sorted(q for q in files if kinds_by[q] and kinds_by[q] <= fixable) or sorted(reg['held']) != sorted(q for q in files if not kinds_by[q] <= fixable):
        bad('register needsChange/held differ from the blocker kinds')
    nr = {x['id'] for x in reg['notRegistered']}
    if nr != files - set(reg['register']):
        bad('notRegistered ids differ from files minus register')
    pre = {x['id'] for x in reg['prerequisitesOutsideLane']}
    need = set()
    for qid in files:
        need |= {p for p in load(data / ('%d.json' % qid))['requirements']['previous'] if p not in files}
    if pre != need:
        bad('prerequisitesOutsideLane %s differs from the actual outside prerequisites %s' % (sorted(pre), sorted(need)))
    for x in reg['prerequisitesOutsideLane']:
        if x['name'] != quest[x['id']]['Name']:
            bad('outside prerequisite %d name %r differs from the sheet' % (x['id'], x['name']))
    # inertness: nothing outside this folder names the folder (except lane delivery files that are not in the repo tree yet)
    needle = 'e27-shb-jobs'
    for sub, pat in (('src', '*.cs'), ('work/original-client-run', '*.py'), ('tools', '*.py')):
        for f in (root / sub).rglob(pat):
            if 'bin' in f.parts or 'obj' in f.parts or 'node_modules' in f.parts:
                continue
            try:
                if needle in f.read_text(encoding='utf-8', errors='ignore'):
                    bad('inertness: %s names %s' % (f.relative_to(root), needle))
            except OSError:
                pass


def _exact(root, territory, base, level):
    p = root / 'data' / 'original-client' / 'npcs' / ('%d.json' % territory)
    if not p.is_file():
        return False
    return any(n['enpcBaseId'] == base and n['instanceId'] == level for n in load(p).get('npcs', []))


def selftest(root, data, exd):
    muts = []

    def m_name(d):
        q = _first(d)
        q['name'] = q['name'] + 'X'
        _dump(d / ('%d.json' % q['questId']), q)

    def m_reg(d):
        r = load(d / 'register.json')
        r['register'] = [68746]
        _dump(d / 'register.json', r)

    def m_bound(d):
        q = _with_kill(d)
        q['kills'][0]['bnpcNameId'] = 189
        _dump(d / ('%d.json' % q['questId']), q)

    def m_flag(d):
        q = _first(d)
        q['registered'] = True
        _dump(d / ('%d.json' % q['questId']), q)

    def m_caps(d):
        q = _first(d)
        q['e27']['closedCapabilities'] = []
        q['capabilities'] = ['cutscene', 'eobj-interact']
        q['questBattles'] = []
        _dump(d / ('%d.json' % q['questId']), q)

    def m_use(d):
        for p_ in sorted(x for x in d.glob('*.json') if x.stem.isdigit()):
            q = load(p_)
            if q['actionUse']:
                q['actionUse'][0]['actionName'] = '不存在的技能'
                _dump(p_, q)
                return

    def m_prev(d):
        q = _first(d)
        q['requirements']['previous'] = [1]
        _dump(d / ('%d.json' % q['questId']), q)

    def m_extra(d):
        _dump(d / '99999999.json', {})

    def m_npc(d):
        q = _first(d)
        q['issuer']['name'] = q['issuer']['name'] + 'Y'
        _dump(d / ('%d.json' % q['questId']), q)

    cases = [('rename a quest', m_name), ('register a blocked quest', m_reg), ('invent a BNpcName binding', m_bound), ('flip registered flag', m_flag),
             ('hide a closed capability', m_caps), ('change previous quest', m_prev), ('forge an action-use', m_use), ('extra quest file', m_extra), ('rename issuer', m_npc)]
    ok = True
    for label, fn in cases:
        tmp = Path(tempfile.mkdtemp(prefix='c5shbjobs-'))
        try:
            d = tmp / 'data'
            shutil.copytree(data, d, ignore=shutil.ignore_patterns('*.py', '__pycache__'))
            fn(d)
            fails = []
            try:
                run(root, d, exd, fails)
            except Exception as e:   # a crash on a mutated file counts as caught
                fails.append('exception %r' % e)
            print('mutation %-28s %s' % (label, 'caught (%d)' % len(fails) if fails else 'NOT CAUGHT'))
            ok = ok and bool(fails)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return ok


def _first(d):
    p = sorted(x for x in d.glob('*.json') if x.stem.isdigit())[0]
    return load(p)


def _with_kill(d):
    for p in sorted(x for x in d.glob('*.json') if x.stem.isdigit()):
        q = load(p)
        if q['kills']:
            return q
    raise SystemExit('no quest with a kill row')


def _dump(p, o):
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(o, f, ensure_ascii=False, indent=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root')
    ap.add_argument('--data')
    ap.add_argument('--exd')
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()
    data = Path(a.data).resolve() if a.data else HERE
    root = Path(a.root).resolve() if a.root else HERE.parents[3]
    exd = Path(a.exd) if a.exd else root.parent / 'FINAL FANTASY XIV TC' / '素材提取' / 'named_tables' / 'exd'
    for need in (root / 'tools' / 'story' / 'tc-layout.json', exd / 'Quest.exh', data / 'register.json'):
        if not need.exists():
            print('missing source: %s' % need)
            return 2
    fails = []
    run(root, data, exd, fails)
    n = len(list(data.glob('[0-9]*.json')))
    if fails:
        print('FAIL %d' % len(fails))
        for f in fails:
            print(' -', f)
        return 1
    print('PASS: %d quest files, register %s' % (n, load(data / 'register.json')['register']))
    if a.selftest and not selftest(root, data, exd):
        print('FAIL: a mutation was not caught')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
