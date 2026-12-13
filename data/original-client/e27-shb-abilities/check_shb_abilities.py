"""Checker for data/original-client/e27-shb-abilities (lane c5-shb-jobs). Read-only; writes nothing in the repo.

Usage: python -I -B -X utf8 check_shb_abilities.py [--root REPO] [--data DIR] [--exd EXD] [--selftest]
  --root  repository root (default: the folder three levels above this file: data/original-client/e27-shb-abilities -> root)
  --data  folder holding <ABBR>.json and index.json (default: the folder of this file)
  --exd   read-only TC sheet export (default: <root>/../FINAL FANTASY XIV TC/素材提取/named_tables/exd)
  --selftest  apply 8 mutations to a temporary copy and require each to be caught
Exit 0 = no problem, 1 = a check failed, 2 = a source is missing.
Re-derived from the Action / Trait / ActionCategory / ClassJob / Quest sheets (tools/job_audit/local_excel.py): the complete id set per job, level, name, cast, recast,
cost, category, GCD flag, unlock quest and its name, trait set. Engine status is re-derived from data/jobs/curated/<job>.kit.json levelBindings, spec-rotations
action ids and curated dispositions. Potency brackets are compared with data/jobs/generated/<job>/actions.json (a parsed tooltip, not a sheet column).
"""
import argparse
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
LV_LO, LV_HI = 71, 80
NEWJOBS = {'GNB', 'DNC'}


def load(p):
    with open(p, encoding='utf-8-sig') as f:
        return json.load(f)


def spec_actions(p):
    out = set()

    def walk(o):
        if isinstance(o, dict):
            if isinstance(o.get('action'), int):
                out.add(o['action'])
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    if p.is_file():
        walk(load(p))
    return out


def all_bindings(root):
    kit_all, spec_all = {}, {}
    for f in sorted((root / 'data' / 'jobs' / 'curated').glob('*.kit.json')):
        for b in load(f).get('levelBindings', []):
            if isinstance(b.get('actionId'), int):
                kit_all.setdefault(b['actionId'], set()).add(f.name.split('.')[0].upper())
    for f in sorted((root / 'data' / 'jobs' / 'spec-rotations').glob('*.json')):
        for i in spec_actions(f):
            spec_all.setdefault(i, set()).add(f.stem.upper())
    return kit_all, spec_all


def run(root, data, exd, fails):
    def bad(msg):
        fails.append(msg)

    sys.path.insert(0, str(root / 'tools' / 'job_audit'))
    sys.path.insert(0, str(root / 'tools' / 'story'))
    from local_excel import read_sheet
    import _msq_schema as sheets
    sch = root / 'tools' / 'job_audit' / 'schemas'
    ACT = read_sheet(exd, 'Action', sch).rows
    TRAIT = read_sheet(exd, 'Trait', sch).rows
    ACAT = read_sheet(exd, 'ActionCategory', sch).rows
    CJ = read_sheet(exd, 'ClassJob', sch).rows
    layout = load(root / 'tools' / 'story' / 'tc-layout.json')['sheets']['Quest']
    physical = {(k, o): n for n, k, o, _ in sheets.named_columns(exd, 'Quest', None)[1]}
    col = {physical[tuple(v)]: k for k, v in layout['fields'].items()}
    sheets.MISSING_PAGES.clear()
    quest = {i: {col[c]: v for c, v in r.items() if c in col} for i, r in sheets.read(exd, 'Quest', want=set(col)).items()}
    abbr2id = {r['Column1']: i for i, r in CJ.items() if r['Column1']}
    index = load(data / 'index.json')
    kit_all, spec_all = all_bindings(root)
    files = sorted(p.stem for p in data.glob('*.json') if p.stem != 'index')
    if files != sorted(j['abbr'] for j in index['jobs']):
        bad('job files %s differ from index.json %s' % (files, [j['abbr'] for j in index['jobs']]))
    if 'BLU' in files:
        bad('BLU table must not exist here (spells belong to lane c5-sys-blue-mage)')
    shb_quests = {int(p.stem) for p in (root / 'data' / 'original-client' / 'quests' / 'e27-shb-jobs').glob('[0-9]*.json')} \
        if (root / 'data' / 'original-client' / 'quests' / 'e27-shb-jobs').is_dir() else None
    for ab in files:
        d = load(data / ('%s.json' % ab))
        t = '%s: ' % ab
        jid = abbr2id.get(ab)
        if jid is None or d['job']['id'] != jid or d['job']['name'] != CJ[jid]['Column0'] or d['job']['nameEnglish'] != CJ[jid]['Column4']:
            bad(t + 'job header differs from the ClassJob sheet')
            continue
        lo, hi = (1, LV_HI) if ab in NEWJOBS else (LV_LO, LV_HI)
        if (d['levelRange']['from_'], d['levelRange']['to']) != (lo, hi):
            bad(t + 'level range %s' % d['levelRange'])
        want = {i for i, a in ACT.items() if a['ClassJob'] == jid and a['Name'] and a['IsPlayerAction'] and lo <= a['ClassJobLevel'] <= hi}
        got = {x['actionId'] for x in d['actions']}
        if got != want:
            bad(t + 'action set differs from the Action sheet: missing %s extra %s' % (sorted(want - got), sorted(got - want)))
        gen = {a['id']: a for a in load(root / 'data' / 'jobs' / 'generated' / ab.lower() / 'actions.json')['actions']}
        kitp = root / 'data' / 'jobs' / 'curated' / (ab.lower() + '.kit.json')
        kit = {b['actionId'] for b in load(kitp).get('levelBindings', []) if isinstance(b.get('actionId'), int)} if kitp.is_file() else set()
        spec = spec_actions(root / 'data' / 'jobs' / 'spec-rotations' / (ab.lower() + '.json'))
        dp = root / 'data' / 'jobs' / 'curated' / (ab.lower() + '.json')
        disp = {x['actionId']: x['disposition'] for x in load(dp).get('dispositions', [])} if dp.is_file() else {}
        if d['engineJob']['curatedKit'] != kitp.is_file() or d['engineJob']['specRotations'] != (root / 'data' / 'jobs' / 'spec-rotations' / (ab.lower() + '.json')).is_file():
            bad(t + 'engineJob flags differ from the files')
        want_rel = {i for i in gen if i not in got and i in ACT and ACT[i]['Name'] and lo <= ACT[i]['ClassJobLevel'] <= hi and ACT[i]['ClassJob'] in (0, -1, jid)}
        got_rel = {x['actionId'] for x in d['relatedActions']}
        if got_rel != want_rel:
            bad(t + 'relatedActions set differs: missing %s extra %s' % (sorted(want_rel - got_rel), sorted(got_rel - want_rel)))
        for x in d['actions'] + d['relatedActions']:
            a = ACT.get(x['actionId'])
            u = '%s%d %s: ' % (t, x['actionId'], x['name'])
            if a is None or a['Name'] != x['name']:
                bad(u + 'name differs from the Action sheet')
                continue
            if x['level'] != a['ClassJobLevel'] or not (lo <= a['ClassJobLevel'] <= hi):
                bad(u + 'level %s vs sheet %s (range %d-%d)' % (x['level'], a['ClassJobLevel'], lo, hi))
            if x['castSeconds'] != a['Cast100ms'] / 10 or x['recastSeconds'] != a['Recast100ms'] / 10 or x['extraCastSeconds'] != a['ExtraCastTime100ms'] / 10:
                bad(u + 'cast/recast differ from the sheet')
            if x['primaryCost'] != dict(type=a['PrimaryCostType'], value=a['PrimaryCostValue']) or x['secondaryCost'] != dict(type=a['SecondaryCostType'], value=a['SecondaryCostValue']):
                bad(u + 'cost differs from the sheet')
            if x['category']['id'] != a['ActionCategory'] or x['category']['name'] != ACAT[a['ActionCategory']]['Column0']:
                bad(u + 'category differs from ActionCategory')
            if x['gcd'] != (a['ActionCategory'] in (2, 3)):
                bad(u + 'gcd flag')
            if x['isPlayerAction'] != bool(a['IsPlayerAction']):
                bad(u + 'isPlayerAction')
            uq = a['UnlockLink'] or None
            if x['unlockQuest'] != uq or (uq in quest and x['unlockQuestName'] != quest[uq]['Name']) or (uq not in quest and x['unlockQuestName'] is not None):
                bad(u + 'unlock quest / name differs from the Action.UnlockLink and Quest sheets')
            if shb_quests is not None and x['unlockQuestInShbSet'] != (uq in shb_quests):
                bad(u + 'unlockQuestInShbSet differs from the quest folder')
            g = gen.get(x['actionId'])
            brk = [dict(fromLevel=b['fromLevel'], toLevel=b['toLevel'], values=b.get('values') or {}) for b in (g or {}).get('parsed', {}).get('levelBrackets', [])]
            if x['potencyBrackets'] != brk:
                bad(u + 'potency brackets differ from data/jobs/generated')
            others = sorted((kit_all.get(x['actionId'], set()) | spec_all.get(x['actionId'], set())) - {ab})
            st = 'implemented' if (x['actionId'] in kit or x['actionId'] in spec) else ('shared-binding' if others else ('disposition-only' if x['actionId'] in disp else 'none'))
            c = x['combat']
            if c['boundByOtherJobs'] != others:
                bad(u + 'boundByOtherJobs differs from the other jobs kit/spec files')
            if c['status'] != st or c['kitBinding'] != (x['actionId'] in kit) or c['specRotation'] != (x['actionId'] in spec) or c['curatedDisposition'] != disp.get(x['actionId']):
                bad(u + 'combat status %s differs from the engine data (%s)' % (c['status'], st))
            if c['status'] == 'implemented' and not (kitp.is_file() or spec):
                bad(u + 'implemented without any engine file')
        wt = {i for i, tr in TRAIT.items() if tr['ClassJob'] == jid and tr['Name'] and lo <= tr['Level'] <= hi}
        gt = {x['traitId'] for x in d['traits']}
        if gt != wt:
            bad(t + 'trait set differs from the Trait sheet: missing %s extra %s' % (sorted(wt - gt), sorted(gt - wt)))
        for x in d['traits']:
            tr = TRAIT.get(x['traitId'])
            if tr and (tr['Name'] != x['name'] or tr['Level'] != x['level'] or (tr['Quest'] or None) != x['unlockQuest']):
                bad('%strait %s differs from the Trait sheet' % (t, x['traitId']))
        ij = next(j for j in index['jobs'] if j['abbr'] == ab)
        if (ij['actions'], ij['relatedActions'], ij['traits']) != (len(d['actions']), len(d['relatedActions']), len(d['traits'])):
            bad(t + 'index counts differ')
        st_counts = [sum(1 for x in d['actions'] if x['combat']['status'] == s) for s in ('implemented', 'shared-binding', 'disposition-only', 'none')]
        if [ij['implemented'], ij['sharedBinding'], ij['dispositionOnly'], ij['none']] != st_counts:
            bad(t + 'index engine counts differ')
    for a in ('CRP', 'GSM'):   # sanity: the sheet abbreviation lookup is the real one
        if a not in abbr2id:
            bad('ClassJob sheet lacks %s' % a)


def selftest(root, data, exd):
    def edit(d, ab, fn):
        p = d / ('%s.json' % ab)
        o = load(p)
        fn(o)
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(o, f, ensure_ascii=False, indent=1)

    cases = [
        ('rename an action', lambda d: edit(d, 'GNB', lambda o: o['actions'][0].__setitem__('name', o['actions'][0]['name'] + 'X'))),
        ('change a level', lambda d: edit(d, 'WHM', lambda o: o['actions'][0].__setitem__('level', 99))),
        ('change recast', lambda d: edit(d, 'DNC', lambda o: o['actions'][3].__setitem__('recastSeconds', 99.5))),
        ('drop a related row', lambda d: edit(d, 'GNB', lambda o: o['relatedActions'].pop())),
        ('drop an action', lambda d: edit(d, 'PLD', lambda o: o['actions'].pop())),
        ('claim implemented', lambda d: edit(d, 'GNB', lambda o: o['actions'][0]['combat'].__setitem__('status', 'implemented'))),
        ('change a cost', lambda d: edit(d, 'MCH', lambda o: o['actions'][0]['primaryCost'].__setitem__('value', 12345))),
        ('forge unlock quest', lambda d: edit(d, 'SAM', lambda o: o['actions'][0].__setitem__('unlockQuest', 68759))),
        ('add BLU table', lambda d: edit(d, 'PLD', lambda o: None) or shutil.copy(d / 'PLD.json', d / 'BLU.json')),
    ]
    ok = True
    for label, fn in cases:
        tmp = Path(tempfile.mkdtemp(prefix='c5shbabil-'))
        try:
            d = tmp / 'data'
            shutil.copytree(data, d, ignore=shutil.ignore_patterns('*.py', '__pycache__'))
            fn(d)
            fails = []
            try:
                run(root, d, exd, fails)
            except Exception as e:
                fails.append('exception %r' % e)
            print('mutation %-22s %s' % (label, 'caught (%d)' % len(fails) if fails else 'NOT CAUGHT'))
            ok = ok and bool(fails)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root')
    ap.add_argument('--data')
    ap.add_argument('--exd')
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()
    data = Path(a.data).resolve() if a.data else HERE
    root = Path(a.root).resolve() if a.root else HERE.parents[2]
    exd = Path(a.exd) if a.exd else root.parent / 'FINAL FANTASY XIV TC' / '素材提取' / 'named_tables' / 'exd'
    for need in (root / 'tools' / 'job_audit' / 'local_excel.py', exd / 'Action.exh', data / 'index.json'):
        if not need.exists():
            print('missing source: %s' % need)
            return 2
    fails = []
    run(root, data, exd, fails)
    if fails:
        print('FAIL %d' % len(fails))
        for f in fails[:60]:
            print(' -', f)
        return 1
    idx = load(data / 'index.json')
    print('PASS: %d jobs, %d actions, %d related, %d traits' % (len(idx['jobs']), sum(j['actions'] for j in idx['jobs']), sum(j['relatedActions'] for j in idx['jobs']), sum(j['traits'] for j in idx['jobs'])))
    if a.selftest and not selftest(root, data, exd):
        print('FAIL: a mutation was not caught')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
