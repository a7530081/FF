"""E27 lane c5-sys-loot-coffers: data checker for the duty coffer pools (read-only; writes only with --write).

Joins every observed coffer pool of data/original-client/duties/cfc-<n>.json (coffers.observedLootTables, tier observation_cluster)
to its layout marker (coffers.markers, tier client_layout; marker -> Treasure row = NonpopInitZone is INFERRED by the duty builder) and
to the installed TC sheets:
  Item     col 9 name (verbatim), col 20 stack size, col 21 unique   (column use as in work/item-data/build_all.py lines 95 and 110)
  Treasure col 8 non-zero (a model/scene reference column; its meaning is not decoded here) and the absence of any item column
and to data/original-client/items/items.json (the host's item rows), which must agree with the sheet.
The result is data/original-client/e27-sys-loot-coffers/pool-evidence.json. Without --write the file is rebuilt in memory and compared.
No drop rate, item count per coffer or roll rule is produced: none exists locally (docs/gap-ledger.md I02).

usage (repo root): work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/original-client-run/e27_loot_coffers_check.py [--write] [--out PATH]
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(os.environ.get('E27_LOOT_ROOT') or Path(__file__).resolve().parents[2])   # override only for a staged copy
sys.path.insert(0, str(ROOT / 'tools/store'))
from exdio import Exh, load_page, read_col  # noqa: E402

CFCS = (4,)   # tracked in HEAD; other cfc-<n>.json files were untracked on 2026-12-12 and are not read
OUT = ROOT / 'data/original-client/e27-sys-loot-coffers/pool-evidence.json'


def sheet(name, cols, keys):
    tc = Path(os.environ.get('E27_TC') or ROOT.parent / 'FINAL FANTASY XIV TC')
    exd = Path(os.environ.get('E27_EXD') or os.environ.get('E27_TC_EXD') or tc / '\u7d20\u6750\u63d0\u53d6/named_tables/exd')
    h = Exh(name, root=exd)
    res = {}
    for page, _ in h.pages:
        for key, _, _, n, body in load_page(name, page, root=exd)[3]:
            if key in keys:
                res[key] = {c: read_col(h, body, c, 0) for c in cols}
    return h, res


def build():
    items_rows = {r['id']: r for r in json.loads((ROOT / 'data/original-client/items/items.json').read_bytes())['rows']}
    duties = []
    problems = []
    for cfc in CFCS:
        rel = 'data/original-client/duties/cfc-%d.json' % cfc
        d = json.loads((ROOT / rel).read_bytes())
        markers = {m['treasureRow']: m for m in d['coffers']['markers']}
        tables = d['coffers']['observedLootTables']
        ids = sorted({i for t in tables for i in t['itemIds']})
        _, item = sheet('Item', (9, 20, 21), set(ids))
        th, treasure = sheet('Treasure', tuple(range(len(Exh('Treasure').cols))), set(markers))
        string_cols = [i for i, (t, _) in enumerate(th.cols) if t == 0]
        coffers = []
        for t in tables:
            row = t['treasureRow']
            mk = markers.get(row)
            if mk is None:
                problems.append('cfc %d pool row %d has no layout marker' % (cfc, row))
            tr = treasure.get(row)
            if tr is None or not tr[8]:
                problems.append('cfc %d Treasure row %d missing or col 8 zero' % (cfc, row))
            pool = []
            for i in t['itemIds']:
                s = item.get(i)
                j = items_rows.get(i)
                if s is None or not s[9]:
                    problems.append('item %d not in the Item sheet' % i); continue
                if j is None or j.get('name') != s[9] or j.get('stack') != s[20] or bool(j.get('unique')) != bool(s[21]):
                    problems.append('item %d items.json disagrees with the sheet' % i)
                pool.append({'item': i, 'name': s[9], 'stack': s[20], 'unique': bool(s[21])})
            coffers.append({
                'treasureRow': row,
                'marker': None if mk is None else {'instanceId': mk['instanceId'], 'position': mk['position'], 'observed': mk.get('observed')},
                'treasureSheet': None if tr is None else {'col8': tr[8], 'nonEmptyStringCols': [c for c in string_cols if tr[c]]},
                'pool': pool,
                'uniqueInPool': sum(p['unique'] for p in pool),
                'tiers': {'pool': t.get('tier'), 'marker': None if mk is None else mk.get('tier'), 'markerRow': 'INFERRED (duty builder note)'},
            })
        unpooled = sorted(set(markers) - {t['treasureRow'] for t in tables})
        duties.append({'cfc': cfc, 'source': rel, 'tcName': d['duty']['tcName'], 'coffers': coffers,
                       'markersWithoutPool': [{'treasureRow': r, 'observed': markers[r].get('observed')} for r in unpooled]})
    doc = {
        'schema': 'e27-sys-loot-coffers/pool-evidence/1',
        'generator': 'work/original-client-run/e27_loot_coffers_check.py',
        'labels': {
            'names': 'MEASURED: TC Item sheet col 9, verbatim',
            'stackUnique': 'MEASURED: TC Item sheet col 20 / col 21 (column use as work/item-data/build_all.py:95,110)',
            'pool': 'observation_cluster (community AkuTrack observation): candidate pool, not drop rates',
            'treasureRow': 'INFERRED: marker NonpopInitZone = Treasure row (duty builder)',
            'rates': 'OPEN: no local sheet lists coffer contents or rates (docs/gap-ledger.md I02)',
        },
        'duties': duties,
    }
    return doc, problems


def main(argv):
    out = Path(argv[argv.index('--out') + 1]) if '--out' in argv else OUT
    doc, problems = build()
    text = json.dumps(doc, ensure_ascii=False, indent=1) + '\n'
    if '--write' in argv:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(text.encode('utf-8'))
    elif not out.exists() or out.read_bytes().decode('utf-8').replace('\r\n', '\n') != text:
        problems.append('pool-evidence.json differs from a rebuild (run with --write and review)')
    n = sum(len(c['pool']) for d in doc['duties'] for c in d['coffers'])
    u = sum(c['uniqueInPool'] for d in doc['duties'] for c in d['coffers'])
    for p in problems:
        print('FAIL', p)
    print('%s coffer pools %d, pool entries %d (unique %d), problems %d' % ('PASS' if not problems else 'FAIL',
          sum(len(d['coffers']) for d in doc['duties']), n, u, len(problems)))
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
