"""Checker for data/original-client/encounters/e28-arr-d2/ (lane enc-arr-d2).
Re-reads the TC sheets: BNpcName column 0 == tcName, Action Name/Cast100ms/CastType/EffectRange == data, BNpcBase ModelChara(Column3)/Rank(Column10),
instance ids exist in spawns/encounters/<t>.json, inert flags, helper (ModelChara 480) never credited, Titan timeline monotone, ids listed.
Usage: python -I -B -X utf8 tools/e28/check_enc_arr_d2.py [--root DIR] [--selftest]"""
import argparse, copy, json, os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HERE / 'tools/job_audit'))
from local_excel import read_sheet
TABLES = Path(os.environ.get('E27_EXD', (Path(__file__).resolve().parents[2].parent / "FINAL FANTASY XIV TC/素材提取/named_tables/exd")))
SCHEMA = HERE / 'tools/job_audit/schemas'
FILES = {1: 1039, 6: 1040, 57: 1046}


def check(root, data=None):
    issues = []
    d0 = Path(root) / 'data/original-client/encounters/e28-arr-d2'
    docs = data if data is not None else {c: json.loads(Path(d0 / ('enc-%d.json' % c)).read_text(encoding='utf8')) for c in FILES}
    idx = json.loads(Path(d0 / 'index.json').read_text(encoding='utf8')) if data is None else {'registered': False, 'enabled': False}
    if data is None and (idx.get('files') != ['enc-%d.json' % c for c in FILES] or (d0 / 'enc-12.json').exists()):
        issues.append('index mismatch or duplicate CFC 12 (owned by d3)')
    if idx.get('registered') or idx.get('enabled'): issues.append('index is not inert')
    ids_n, ids_a, ids_b = set(), set(), set()
    for d in docs.values():
        for b in d['bosses']:
            ids_n.add(b['bnpcName']); ids_b |= set(b['creditBases']) | {r['base'] for r in b['rejectedForDeathCredit']}
            for x in b['abilities'] + b['supersededAbilities']: ids_a.add(x['actionId'])
            for x in b['adds']: ids_n.add(x['bnpcName']); ids_b.add(x['base'])
        for t in d['trash']: ids_n.add(t['bnpcName']); ids_b.add(t['bnpcBase'])
    names = read_sheet(TABLES, 'BNpcName', source_columns={0}).rows
    acts = read_sheet(TABLES, 'Action', SCHEMA, row_ids=ids_a).rows
    bases = read_sheet(TABLES, 'BNpcBase', row_ids=ids_b).rows

    def nm(n, text, where):
        if names.get(n, {}).get('Column0') != text: issues.append('%s: name %s text %r != sheet %r' % (where, n, text, names.get(n, {}).get('Column0')))

    for cfc, d in docs.items():
        w = 'cfc %d' % cfc
        if d.get('registered') or d.get('enabled'): issues.append(w + ': not inert')
        if d['winCondition'].get('registered'): issues.append(w + ': winCondition registered')
        enc = json.loads(Path(Path(root) / ('data/original-client/spawns/encounters/%d.json' % FILES[cfc])).read_text(encoding='utf8')) if (Path(root) / ('data/original-client/spawns/encounters/%d.json' % FILES[cfc])).exists() else None
        inst = {p['instanceId'] for g in enc['ambient'] for p in g['points']} if enc else None
        groups = {g['groupKey'] for g in enc['ambient']} if enc else None
        if not any(b['role'] == 'final' for b in d['bosses']): issues.append(w + ': no final boss')
        for b in d['bosses']:
            ww = w + ' ' + str(b['tcName'])
            nm(b['bnpcName'], b['tcName'], ww)
            for cb in b['creditBases']:
                r = bases.get(cb)
                if not r: issues.append('%s: credit base %s has no sheet row' % (ww, cb))
                elif r.get('Column3') == 480: issues.append('%s: credit base %s is a ModelChara 480 helper' % (ww, cb))
            for r in b['rejectedForDeathCredit']:
                if r['base'] in b['creditBases']: issues.append('%s: base %s both credited and rejected' % (ww, r['base']))
            for x in b['adds']:
                nm(x['bnpcName'], x['tcName'], ww + ' add')
                if x.get('mayRaiseBossDown'): issues.append(ww + ': add may raise boss-down')
            if b['hp']['value'] is not None and b['hp']['label'] == 'OPEN': issues.append(ww + ': hp has a value but is labelled OPEN')
            for a in b['abilities'] + b['supersededAbilities']:
                r = acts.get(a['actionId'])
                if r is None: issues.append('%s: action %s has no sheet row' % (ww, a['actionId'])); continue
                if (r.get('Name') or '') != (a['name'] or ''): issues.append('%s: action %s name %r != sheet %r' % (ww, a['actionId'], a['name'], r.get('Name')))
                if round((r.get('Cast100ms') or 0) / 10, 1) != a['castSeconds']: issues.append('%s: action %s cast differs from sheet' % (ww, a['actionId']))
                if r.get('CastType') != a['castType'] or r.get('EffectRange') != a['effectRange']: issues.append('%s: action %s castType/effectRange differ from sheet' % (ww, a['actionId']))
            pl = b['placement']
            if inst is not None:
                for i in pl.get('instanceIds', []):
                    if i not in inst: issues.append('%s: instance id %s not in the placement file' % (ww, i))
                if pl.get('group') and pl['group'] not in groups: issues.append('%s: group %s not in the placement file' % (ww, pl['group']))
            tl = b['timeline']
            if tl['mode'] == 'phased':
                listed = {a['actionId'] for a in b['abilities']}
                for ph in tl['phases']:
                    last = -1
                    for e in ph['events']:
                        if e['offsetSeconds'] < last: issues.append('%s: %s offsets not monotone' % (ww, ph['phase']))
                        last = e['offsetSeconds']
                        if e['actionId'] is not None and e['actionId'] not in listed: issues.append('%s: timeline action %s not in the ability list' % (ww, e['actionId']))
                    if ph['loop'] and ph['loop']['toOffsetSeconds'] >= ph['loop']['fromOffsetSeconds']: issues.append('%s: bad loop' % ww)
            elif tl['mode'] != 'fallback' or tl['label'] != '改編 fallback': issues.append(ww + ': timeline mode must be phased or labelled 改編 fallback')
        for t in d['trash']:
            nm(t['bnpcName'], t['tcName'], w + ' trash')
            if inst is not None:
                for i in t['instanceIds']:
                    if i not in inst: issues.append('%s: trash instance %s missing' % (w, i))
    return issues, docs


def selftest(root):
    base_issues, docs = check(root)
    if base_issues: print('baseline not clean:', base_issues[:3]); return 1
    cases = []
    def mut(label, fn):
        d = copy.deepcopy(docs); fn(d); iss, _ = check(root, d); cases.append((label, bool(iss)))
    mut('wrong boss name', lambda d: d[6]['bosses'][2].__setitem__('tcName', '阿芒迪娜'))
    mut('helper credited', lambda d: d[57]['bosses'][0]['creditBases'].append(434))
    mut('registered', lambda d: d[1].__setitem__('registered', True))
    mut('wrong cast', lambda d: d[57]['bosses'][0]['abilities'][0].__setitem__('castSeconds', 9.9))
    mut('bad instance id', lambda d: d[6]['trash'][0]['instanceIds'].append(1))
    mut('timeline action not listed', lambda d: d[57]['bosses'][0]['timeline']['phases'][0]['events'][0].__setitem__('actionId', 999999))
    mut('add raises boss-down', lambda d: d[6]['bosses'][2]['adds'][0].__setitem__('mayRaiseBossDown', True))
    for l, ok in cases: print(('detected: ' if ok else 'MISSED: ') + l)
    return 0 if all(ok for _, ok in cases) else 1


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--root', default=str(HERE)); ap.add_argument('--selftest', action='store_true'); a = ap.parse_args()
    if a.selftest: sys.exit(selftest(a.root))
    iss, docs = check(a.root)
    print('%d encounters, %d bosses, %d trash groups, %d issues' % (len(docs), sum(len(d['bosses']) for d in docs.values()), sum(len(d['trash']) for d in docs.values()), len(iss)))
    for i in iss[:40]: print(' -', i)
    sys.exit(1 if iss else 0)
