"""E27 wire-housing data check: every row, name and point in e27_housing_front.py and src/Reimagined.OriginalFront/E27/HousingHost.cs
against the read-only local sources. Reads only; writes nothing. Run: python -I -B -X utf8 e27_housing_check_data.py
Sources: TC sheets under E27_EXD through tools/job_audit/local_excel.py, each EXH
validated against the R10 schema layout (same validation as the doh lanes' sheet helper: header sha256, physical offset/type per field);
data/original-client/travel/warps.json; the baked marker file of s1h1 (state/conversion-cache, read only; SKIP when absent).
"""
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'tools', 'job_audit'))
TC = Path(os.environ.get('E27_TC') or Path(ROOT).parent / 'FINAL FANTASY XIV TC')
ASSETS = Path(os.environ.get('E27_EXD') or os.environ.get('TC_EXD') or TC / '素材提取/named_tables/exd')
SCHEMA = Path(os.environ.get('E27_R10_SCHEMA') or TC / 'FFXIV_TW73_R10_2026-12-10/legacy/r6/catalog/schema')
MARKERS = os.path.join(ROOT, 'state', 'conversion-cache', 'territories', 's1h1', 'scene', 'markers.json')

import e27_housing_front as ehf     # noqa: E402

R = []


def check(name, ok, info=''):
    R.append(bool(ok))
    print(('PASS ' if ok else 'FAIL ') + name + ((' :: ' + str(info)) if info and not ok else ''))


def table(name, keys, ids=None):
    from local_excel import read_sheet
    from pathlib import Path
    with open(os.path.join(SCHEMA, name + '.json'), 'rb') as f:
        layout = json.loads(f.read())
    with open(os.path.join(ASSETS, name + '.exh'), 'rb') as f:
        h = hashlib.sha256(f.read()).hexdigest()
    if h != layout['header_sha256']:
        raise ValueError('EXH differs from the schema layout: ' + name)
    fields = {f['name']: f for f in layout['fields'] if f['name'] in keys}
    if fields.keys() != set(keys):
        raise ValueError((name, set(keys) - fields.keys()))
    sheet = read_sheet(Path(ASSETS), name, row_ids=None if ids is None else set(ids), source_columns={f['original_index'] for f in fields.values()})
    phys = {c['sourceColumn']: c for c in sheet.columns}
    mp = {}
    for k, f in fields.items():
        c = phys[f['original_index']]
        if (c['offset'], c['type']) != (f['original_offset'], f['original_type_code']):
            raise ValueError((name, k))
        mp[k] = c['name']
    print('  sheet %s EXH sha256 %s' % (name, h))
    return {i: {k: d[v] for k, v in mp.items()} for i, d in sheet.rows.items()}


def main():
    cs = open(os.path.join(ROOT, 'src', 'Reimagined.OriginalFront', 'E27', 'HousingHost.cs'), encoding='utf-8').read()
    host = {}
    for m in re.finditer(r'new\((\d+), (\d+), "([^"]+)", (\d+), (\d+), new\(([-\d.]+)f, ([-\d.]+)f, ([-\d.]+)f\), (\d+), (\d+), '
                         r'(null|new\(([-\d.]+)f, ([-\d.]+)f, ([-\d.]+)f\)), ([-\d.]+), "(\w+)", (\d+)\)', cs):
        g = m.groups()
        host[int(g[0])] = dict(base=int(g[1]), name=g[2], territory=int(g[3]), instance=int(g[4]), pos=[float(x) for x in g[5:8]],
                               dest=int(g[8]), pop=int(g[9]), point=None if g[10] == 'null' else [float(x) for x in g[11:14]],
                               yaw=float(g[14]), source=g[15], quest=int(g[16]))
    check('host: %d ward warp records parsed from HousingHost.cs' % len(host), len(host) == 4 and set(host) == set(ehf.WARD_WARPS), sorted(host))

    tt = table('TerritoryType', ['Name', 'PlaceName', 'TerritoryIntendedUse'])
    pn = table('PlaceName', ['Name'])
    use13 = {i for i, r in tt.items() if r['TerritoryIntendedUse'] == 13}
    use14 = {i for i, r in tt.items() if r['TerritoryIntendedUse'] == 14}
    check('TerritoryType: TerritoryIntendedUse 13 rows are exactly the front/host housing areas %s' % sorted(ehf.AREAS), use13 == set(ehf.AREAS), sorted(use13))
    check('PlaceName: the area names are verbatim', all(pn[tt[t]['PlaceName']]['Name'] == n for t, n in ehf.AREAS.items()),
          {t: pn[tt[t]['PlaceName']]['Name'] for t in ehf.AREAS})
    check('TerritoryType: TerritoryIntendedUse 14 rows are exactly the %d interiors' % len(ehf.INTERIORS), use14 == set(ehf.INTERIORS), sorted(use14 ^ set(ehf.INTERIORS)))

    w = table('Warp', ['Question', 'PopRange', 'TerritoryType', 'WarpLogic', 'WarpCondition'])
    wl = table('WarpLogic', ['WarpName'])
    wc = table('WarpCondition', ['RequiredQuest1', 'RequiredQuest2', 'RequiredQuest3', 'RequiredQuest4'])
    e, x = w[ehf.WARP_ENTER_HOUSE], w[ehf.WARP_EXIT_HOUSE]
    check('Warp 131148/131149: questions, WarpLogic names, TerritoryType 0 and PopRange 0 (destination supplied by the server: OPEN)',
          (e['Question'], wl[e['WarpLogic']]['WarpName'], e['TerritoryType'], e['PopRange']) == ('要進入這間房屋嗎？', 'WarpHousingEnterHouse', 0, 0)
          and (x['Question'], wl[x['WarpLogic']]['WarpName'], x['TerritoryType'], x['PopRange']) == ('要離開這間房屋嗎？', 'WarpHousingExitHouse', 0, 0), (e, x))
    for row, r in sorted(host.items()):
        s = w[row]
        quests = [q for q in (wc[s['WarpCondition']]['RequiredQuest%d' % i] for i in (1, 2, 3, 4)) if q]
        check('Warp %d: destination %d PopRange %d, required quest %s' % (row, r['dest'], r['pop'], r['quest'] or '-'),
              (s['TerritoryType'], s['PopRange']) == (r['dest'], r['pop']) and quests == ([r['quest']] if r['quest'] else [])
              and ehf.WARD_WARPS[row][3] == r['dest'], (s, quests))

    en = table('ENpcResident', ['Singular'], ids=[r['base'] for r in host.values()])
    qs = table('Quest', ['Name'], ids=[r['quest'] for r in host.values() if r['quest']])
    check('ENpcResident: holder names verbatim (host and front)', all(en[r['base']]['Singular'] == r['name'] == ehf.WARD_WARPS[k][1] for k, r in host.items()),
          {k: en[r['base']]['Singular'] for k, r in host.items()})
    print('  required quests: %s' % {q: v['Name'] for q, v in qs.items()})

    with open(os.path.join(ROOT, 'data', 'original-client', 'travel', 'warps.json'), encoding='utf-8') as f:
        wj = {r['warpRow']: r for r in json.load(f)['warps']}
    for row, r in sorted(host.items()):
        hs = [h for h in wj[row]['holders'] if h['sourceKind'] == 'ENpc' and h['sourceId'] == r['base']]
        ok = len(hs) == 1 and hs[0]['territory'] == r['territory'] and [p['instanceId'] for p in hs[0]['placements']] == [r['instance']] \
            and all(abs(a - b) < 1e-3 for a, b in zip(hs[0]['placements'][0]['position'], r['pos'])) and hs[0]['requiredQuests'] == ([r['quest']] if r['quest'] else [])
        check('warps.json: Warp %d holder ENpc %d in %d, instance %d, position, required quests' % (row, r['base'], r['territory'], r['instance']), ok, hs)
    check('warps.json: 131148/131149 have no holder (door EObj not resolved there: OPEN)', wj[131148]['holders'] == [] and wj[131149]['holders'] == [])

    pointed = {k: r for k, r in host.items() if r['point'] is not None}
    check('host: Mist, Lavender Beds and Goblet points known, Empyreum OPEN',
          set(pointed) == {131160, 131150, 131162} and host[131160]['source'] == 'markers'
          and host[131395]['source'] == 'open')
    with open(os.path.join(ROOT, 'data', 'original-client', 'travel', 'blk-territories-arr', 'warp-arrivals.json'), encoding='utf-8') as f:
        arrivals = json.load(f)['warps']
    for row, bg in ((131150, 'f1h1'), (131162, 'w1h1')):
        r = host[row]
        matches = [w for w in arrivals if w['warpRow'] == row]
        a = matches[0]['arrival'] if len(matches) == 1 else {}
        check('warp-arrivals: Warp %d unique PopRange, territory, point and yaw' % row,
              len(matches) == 1 and r['source'] == 'arrivals' and r['pop'] == matches[0]['popRange']
              and r['dest'] == matches[0]['destTerritory'] and a['territoryCandidates'] == [r['dest']]
              and bg == a['bg'] and r['point'] == a['position'] and r['yaw'] == a['facing'], matches)
    if not os.path.isfile(MARKERS):
        print('SKIP markers: %s absent (point of 131160 not re-measured)' % MARKERS)
    else:
        with open(MARKERS, 'rb') as f:
            raw = f.read()
        pops = {int(p['InstanceId']): p for p in json.loads(raw)['markers'].get('popRanges', [])}
        p = pops.get(4664433)
        r = host[131160]
        ok = p is not None and all(abs(round(float(a), 3) - b) < 1e-3 for a, b in zip(p['position'], r['point'])) \
            and abs(round(math.atan2(p['matrix'][8], p['matrix'][10]), 4) - r['yaw']) < 1e-4
        check('markers s1h1 (sha256 %s): PopRange 4664433 point and yaw = host 131160 destination' % hashlib.sha256(raw).hexdigest(), ok, p)

    print('%d/%d passed' % (sum(R), len(R)))
    return 0 if all(R) else 1


if __name__ == '__main__':
    sys.exit(main())
