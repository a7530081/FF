"""Checker for lane c5-ew-jobs (Endwalker job quests + Lv 81-90 ability tables). Offline, read-only.
Run: <venv python> -I -B -X utf8 data/original-client/quests/e27-ew-jobs/check_ew_jobs.py [--selftest]
Lane data is found next to this file (quests/e27-ew-jobs, ../../e27-ew-abilities). Repo sources and the TC sheets are read from EWJ_ROOT (default: the repo root above this file);
EWJ_EXD overrides the sheet folder (default: <repo root>/../FINAL FANTASY XIV TC/素材提取/named_tables/exd). Writes nothing."""
import copy
import hashlib
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
QDIR, ADIR = HERE, HERE.parents[1] / 'e27-ew-abilities'
ROOT = Path(os.environ.get('EWJ_ROOT') or HERE.parents[3]).resolve()
EXD = Path(os.environ.get('EWJ_EXD') or (ROOT.parent / 'FINAL FANTASY XIV TC' / '素材提取' / 'named_tables' / 'exd'))
sys.path.insert(0, str(ROOT / 'tools' / 'story'))
sys.path.insert(0, str(ROOT / 'tools' / 'job_audit'))
import _msq_schema as sheets  # noqa: E402
from local_excel import read_sheet  # noqa: E402

LO, HI = 81, 90
JOB_GENRES, ROLE_GENRES = {191, 192}, {219, 220, 221, 222, 223, 224}


def load(p):
    with open(p, encoding='utf-8-sig') as f:
        return json.load(f)


# ---- sheets (MEASURED re-reads) --------------------------------------------------------------------------------------------------------
lay = load(ROOT / 'tools' / 'story' / 'tc-layout.json')['sheets']['Quest']
assert hashlib.sha256(open(EXD / 'Quest.exh', 'rb').read()).hexdigest() == lay['headerSha256']
_ph = {(k, o): n for n, k, o, _ in sheets.named_columns(EXD, 'Quest', None)[1]}
_col = {_ph[tuple(v)]: k for k, v in lay['fields'].items()}
Q = {i: {_col[c]: v for c, v in r.items() if c in _col} for i, r in sheets.read(EXD, 'Quest', want=set(_col)).items()}
ENPC = sheets.read(EXD, 'ENpcResident', want={'Column0'})
SCH = ROOT / 'tools' / 'job_audit' / 'schemas'
CC = read_sheet(EXD, 'ClassJobCategory', SCH)
ACT = read_sheet(EXD, 'Action', SCH).rows
TRT = read_sheet(EXD, 'Trait', SCH).rows
JOBABBR = [c['name'] for c in CC.columns if c['name'] not in ('Name', 'ADV') and not c['name'].startswith('Unknown')]
_cs = open(ROOT / 'src' / 'Reimagined.Runs' / 'ClientQuests.cs', encoding='utf-8-sig').read()
_blk = _cs[_cs.index('CombatCategories = new'):]
CATEGORY_JOBS_KEYS = set(re.findall(r'\["([^"]+)"\]\s*=', _blk[:_blk.index('};')]))
SERVED = set(re.findall(r'"([^"]+)"', next(l for l in _cs.splitlines() if ' FrontServedCapabilities = ' in l)))
PLAYABLE_IDS = {q['questId'] for q in load(ROOT / 'data' / 'original-client' / 'quests' / 'playable.json')['quests']}
GIDX = {j['abbr']: j for j in load(ROOT / 'data' / 'jobs' / 'generated' / 'index.json')['jobs']}
COMBAT_IDS = {j['id'] for j in GIDX.values()}


def expected_scope():
    return sorted(i for i, q in Q.items() if q['Expansion'] == 4 and q['JournalGenre'] in (JOB_GENRES | ROLE_GENRES))


# ---- checks (each takes the loaded lane data and returns a list of failure strings so the self test can plant mistakes) -----------------
def check_quests(reg, inv, drafts):
    f = []
    scope = expected_scope()
    if len(scope) != 46:
        f.append('scope size %d != 46' % len(scope))
    if reg['scope']['ids'] != scope or [r['id'] for r in inv] != scope:
        f.append('scope ids differ from the Quest sheet (Expansion 4, genres 191/192/219-224)')
    if reg.get('registered') or reg.get('enabled') or reg.get('live'):
        f.append('register is not inert')
    served_only = []
    for r in inv:
        q, i = Q.get(r['id']), r['id']
        if not q:
            f.append('%s not in the Quest sheet' % i)
            continue
        if r['name'] != q['Name'] or r['level'] != q['ClassJobLevel.0'] or r['genreId'] != q['JournalGenre']:
            f.append('%d name/level/genre differ from the sheet' % i)
        if r['previous'] != [q['PreviousQuest.%d' % j] for j in range(3) if q['PreviousQuest.%d' % j]]:
            f.append('%d previous differs from the sheet' % i)
        for k in ('issuer', 'receiver'):
            if r[k]['name'] != ENPC[r[k]['id']]['Column0']:
                f.append('%d %s name differs from ENpcResident' % (i, k))
        g = r['classGate']
        if sorted(g['jobsAdmitted']) != sorted(a for a in JOBABBR if CC.rows[g['categoryId']].get(a)):
            f.append('%d class gate jobs differ from ClassJobCategory %d' % (i, g['categoryId']))
        if g['categoryEnforcedByAcceptBlock'] != (g['categoryName'] in CATEGORY_JOBS_KEYS):
            f.append('%d categoryEnforcedByAcceptBlock differs from ClientQuests.CategoryJobs' % i)
        if g['categoryName'] != CC.rows[g['categoryId']]['Name']:
            f.append('%d category name differs from ClassJobCategory sheet' % i)
        if q['JournalGenre'] in JOB_GENRES and q['ClassJobLevel.0'] > 80:
            f.append('%d job quest above Lv80' % i)
        if q['JournalGenre'] in ROLE_GENRES and not 85 <= q['ClassJobLevel.0'] <= 90:
            f.append('%d role quest outside Lv85-90' % i)
        caps = set(r['capabilities'])
        if sorted(caps - SERVED) != r['closedCapabilities']:
            f.append('%d closedCapabilities inconsistent with FrontServedCapabilities' % i)
        d = drafts.get(i)
        if not d or d['registered'] or d['enabled'] or d['questId'] != i or d['name'] != q['Name']:
            f.append('%d draft missing, not inert or wrong' % i)
        blockers_exist = bool(r['blockers']) and bool([k for k in r['blockerKinds']])
        if r['registrable'] != (not r['blockerKinds']):
            f.append('%d registrable inconsistent with blockerKinds' % i)
        if r['id'] in reg['quests']:
            if r['blockerKinds'] or r['closedCapabilities'] or r['questBattles'] or r['instanceContent']:
                f.append('%d registered although it has blockers/closed capabilities' % i)
            if any(p not in PLAYABLE_IDS and p not in reg['quests'] for p in r['previous']):
                f.append('%d registered with an unreachable prerequisite' % i)
        elif not r['blockerKinds']:
            f.append('%d has no blockers but is not registered' % i)
        if not r['closedCapabilities'] and not r['questBattles'] and not r['instanceContent']:
            served_only.append(i)
        if r['classGate']['classJobRequired'] and r['classGate']['classJobRequired'] not in COMBAT_IDS:
            f.append('%d ClassJobRequired is not a combat job id' % i)
        if r['id'] == 70115 and 'prerequisite-semantics-open' not in r['blockerKinds']:
            f.append('70115 lost its OPEN join-semantics blocker')
    if sorted(served_only) != reg['onlyServedCapabilityDrafts']:
        f.append('onlyServedCapabilityDrafts differs from the inventory')
    return f


def check_abilities(index, jobs):
    f = []
    seen = set()
    for j in index['jobs']:
        d = jobs[j['abbr']]
        if d['job']['id'] != GIDX[j['abbr']]['id']:
            f.append('%s job id differs from generated/index.json' % j['abbr'])
        for a in d['actions']:
            r = ACT.get(a['id'])
            if r is None:
                f.append('action %s not in the sheet' % a['id'])
                continue
            seen.add(a['id'])
            if a['nameTc'] != r['Name']:
                f.append('action %d name %r != sheet %r' % (a['id'], a['nameTc'], r['Name']))
            if not LO <= a['level'] <= HI or a['level'] != r['ClassJobLevel']:
                f.append('action %d level %s != sheet %s' % (a['id'], a['level'], r['ClassJobLevel']))
            if abs(a['castSeconds'] - r['Cast100ms'] / 10) > 1e-9 or abs(a['recastSeconds'] - r['Recast100ms'] / 10) > 1e-9:
                f.append('action %d cast/recast differ from the sheet' % a['id'])
            pc = a['primaryCost']
            if (pc and (pc['type'], pc['value'])) != ((r['PrimaryCostType'], r['PrimaryCostValue']) if r['PrimaryCostType'] else None) and not (pc is None and not r['PrimaryCostType']):
                f.append('action %d primary cost differs from the sheet' % a['id'])
            if a['maxCharges'] != r['MaxCharges'] or a['sheetClassJob'] != r['ClassJob'] or a['isPlayerAction'] != r['IsPlayerAction'] or a['isPvP'] != r['IsPvP']:
                f.append('action %d charges/ClassJob/IsPlayerAction/IsPvP differ from the sheet' % a['id'])
            if a['actionCategory']['id'] != r['ActionCategory'] or a['sheetClassJobCategory'] != r['ClassJobCategory']:
                f.append('action %d category differs from the sheet' % a['id'])
            for b in a['potencyByBracket']:
                if not (b['fromLevel'] <= HI and b['toLevel'] >= a['level']):
                    f.append('action %d potency bracket outside the level range' % a['id'])
            # independent implementation re-check: raw text search of the named file, not the structured walk
            st = a['implementation']['state']
            txt = {t: open(ROOT / p, encoding='utf-8-sig').read() for t, p in a['implementation']['files'].items()}
            if st == 'absent' and a['implementation']['files']:
                f.append('action %d absent but lists files' % a['id'])
            if st != 'absent' and not all(re.search(r'(?<![0-9])%d(?![0-9])' % a['id'], t) for t in txt.values()):
                f.append('action %d implementation file does not contain the id' % a['id'])
            if st == 'rotation-data' and not any(p.startswith(('data/jobs/spec-rotations/', 'data/jobs/strategies/')) for p in a['implementation']['files'].values()):
                f.append('action %d rotation-data without a rotation file' % a['id'])
        for t in d['traits']:
            r = TRT.get(t['id'])
            if r is None or r['Name'] != t['nameTc'] or r['Level'] != t['level'] or not LO <= t['level'] <= HI or r['ClassJob'] != t['classJobId']:
                f.append('trait %s differs from the Trait sheet' % t['id'])
    # completeness: the other direction
    want = {i for i, r in ACT.items() if LO <= r['ClassJobLevel'] <= HI and r['IsPlayerAction'] and not r['IsPvP']}
    gath = {o['id'] for o in index['outOfScopeGatherers']}
    for i in sorted(want - seen - gath):
        f.append('sheet player action %d (%s) missing from every job table' % (i, ACT[i]['Name']))
    for i in gath:
        if ACT[i]['ClassJob'] not in (16, 17, 18):
            f.append('out-of-scope action %d is not a gatherer row' % i)
    wt = {i for i, r in TRT.items() if LO <= r['Level'] <= HI and r['ClassJob'] in COMBAT_IDS}
    have = {t['id'] for d in jobs.values() for t in d['traits']}
    for i in sorted(wt - have):
        f.append('sheet trait %d missing from the job tables' % i)
    return f


def load_lane():
    reg = load(QDIR / 'register.json')
    inv = load(QDIR / 'inventory.json')['quests']
    drafts = {r['id']: load(QDIR / ('%d.json' % r['id'])) for r in inv}
    index = load(ADIR / 'index.json')
    jobs = {j['abbr']: load(ADIR / ('%s.json' % j['abbr'])) for j in index['jobs']}
    return reg, inv, drafts, index, jobs


def selftest(reg, inv, drafts, index, jobs):
    """Plant mistakes in copies; every one must be caught."""
    caught = 0
    tests = []

    def t(name, mut, fn):
        nonlocal caught
        r2, i2, d2, x2, j2 = (copy.deepcopy(v) for v in (reg, inv, drafts, index, jobs))
        mut(r2, i2, d2, x2, j2)
        got = (check_quests(r2, i2, d2) if fn == 'q' else check_abilities(x2, j2))
        tests.append((name, bool(got)))
        caught += bool(got)
    t('rename a quest', lambda r, i, d, x, j: i[0].update(name='x'), 'q')
    t('change a quest level', lambda r, i, d, x, j: i[3].update(level=99), 'q')
    t('drop a previous quest', lambda r, i, d, x, j: i[1].update(previous=[]), 'q')
    t('wrong issuer name', lambda r, i, d, x, j: i[2]['issuer'].update(name='x'), 'q')
    t('force-register a blocked quest', lambda r, i, d, x, j: r['quests'].append(69638), 'q')
    t('register becomes live', lambda r, i, d, x, j: r.update(live=True), 'q')
    t('draft becomes enabled', lambda r, i, d, x, j: d[69603].update(enabled=True), 'q')
    t('drop a quest from the scope', lambda r, i, d, x, j: (i.pop(), r['scope']['ids'].pop()), 'q')
    t('claim a class gate is enforced', lambda r, i, d, x, j: i[1]['classGate'].update(categoryEnforcedByAcceptBlock=True), 'q')
    t('remove the 70115 OPEN blocker', lambda r, i, d, x, j: next(q for q in i if q['id'] == 70115).update(blockerKinds=['scene-dispatch-open']), 'q')
    t('wrong action level', lambda r, i, d, x, j: j['SGE']['actions'][0].update(level=85), 'a')
    t('wrong recast', lambda r, i, d, x, j: j['BLM']['actions'][0].update(recastSeconds=99.0), 'a')
    t('wrong cast', lambda r, i, d, x, j: j['BLM']['actions'][1].update(castSeconds=9.9), 'a')
    t('renamed action', lambda r, i, d, x, j: j['RPR']['actions'][0].update(nameTc='x'), 'a')
    t('dropped action row', lambda r, i, d, x, j: j['WHM']['actions'].pop(next(k for k, a in enumerate(j['WHM']['actions']) if a['isPlayerAction'])), 'a')
    t('dropped trait', lambda r, i, d, x, j: j['PLD']['traits'].pop(), 'a')
    t('implementation claim without a file', lambda r, i, d, x, j: j['MCH']['actions'][0]['implementation'].update(state='rotation-data', files={'specRotation': 'data/jobs/rotations/mch.json'}), 'a')
    t('gatherer row hidden', lambda r, i, d, x, j: x['outOfScopeGatherers'].pop(), 'a')
    return caught, len(tests), [n for n, ok in tests if not ok]


def main():
    reg, inv, drafts, index, jobs = load_lane()
    fails = check_quests(reg, inv, drafts) + check_abilities(index, jobs)
    for m in fails:
        print('FAIL', m)
    print('check_ew_jobs: %d failures; quests %d registered %s; ability rows %d traits %d' % (
        len(fails), len(inv), reg['quests'], index['totals']['actions'], index['totals']['traits']))
    if '--selftest' in sys.argv:
        c, n, missed = selftest(reg, inv, drafts, index, jobs)
        print('selftest: %d of %d planted mistakes caught%s' % (c, n, '' if c == n else ' MISSED ' + ', '.join(missed)))
        if c != n:
            fails.append('selftest')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
