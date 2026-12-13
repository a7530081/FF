"""Checker for data/original-client/e27-open-aetheryte/ (engineering check only; never client behaviour).

Checks: the table equals a fresh build from repo data; ids unique; every placed row follows handler = 0x50000 + id; teleport-listed rows are
kind aetheryte; aethernet groups equal travel/aetherytes.json; gaps = exactly the rows without placement or arrival, each with a reason;
counts agree with the rows; names verbatim from the installed TC sheets (Aetheryte -> PlaceName; a shard with an empty PlaceName uses its
AethernetName PlaceName, which is how travel/aetherytes.json names it) and territory equal to the Aetheryte row. The Aetheryte column
positions (Column14 PlaceName, Column15 AethernetName, Column16 TerritoryType) are INFERRED from the local sheet (row 2 = 格里達尼亞新街,
territory 132); the sheet check is SKIPPED when the TC install is absent.
Usage (repo root): python -I -B -X utf8 tools/e27_open_aetheryte/check_open_aetheryte.py [--table <file>] [--json]
Env REPO_ROOT = repo whose data is read; E27_TC_EXD = TC named_tables/exd. Exit 0 = no error.
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_attunement_table as b   # noqa: E402

_exd = os.environ.get('E27_TC_EXD') or os.environ.get('FFXIV_TC_EXD')
EXD = Path(_exd) if _exd else None
DEFAULT_TABLE = HERE.parents[1] / 'data' / 'original-client' / 'e27-open-aetheryte' / 'attunement-table.json'


def tc_names(ids):
    if EXD is None or not EXD.is_dir():
        return None
    sys.path.insert(0, str(Path(b.ROOT) / 'tools' / 'job_audit'))
    import local_excel as le   # noqa: E402
    ae = le.read_sheet(EXD, 'Aetheryte', row_ids=set(ids))
    pids = {v for r in ae.rows.values() for v in (r['Column14'], r['Column15'])}
    pn = le.read_sheet(EXD, 'PlaceName', row_ids=pids | {0})
    out = {}
    for i, r in ae.rows.items():
        main = pn.rows[r['Column14']]['Column0'] if r['Column14'] in pn.rows else None
        net = pn.rows[r['Column15']]['Column0'] if r['Column15'] and r['Column15'] in pn.rows else ''
        out[i] = dict(name=main or net, aethernetName=net, territory=r['Column16'])
    return out


def check(table_path=DEFAULT_TABLE, register=None):
    errors, notes = [], []
    E = errors.append
    if register is None:
        register = json.loads(DEFAULT_TABLE.with_name('register.json').read_bytes())
    if register.get('enabled') is not False or not register.get('open'):
        E('registration must remain disabled')
    with open(table_path, encoding='utf8') as f:
        t = json.load(f)
    if t != b.build():
        E('table is stale (differs from a fresh build of repo data)')
    rows = t['rows']
    ids = [r['aetheryteId'] for r in rows]
    if len(ids) != len(set(ids)):
        E('aetheryte ids not unique')
    for r in rows:
        if any(p['handlerId'] != 0x50000 + r['aetheryteId'] for p in r['placement']) or not r['handlerRuleMatches']:
            E('%d: handler is not 0x50000 + id' % r['aetheryteId'])
        if r['teleportListed'] and r['kind'] != 'aetheryte':
            E('%d: teleport-listed but kind %s' % (r['aetheryteId'], r['kind']))
    groups = {}
    for r in rows:
        if r['group']:
            groups.setdefault(r['group'], []).append(r['aetheryteId'])
    src = b.J('data/original-client/travel/aetherytes.json')['aethernetGroups']
    if {int(k): sorted(v) for k, v in src.items()} != {k: sorted(v) for k, v in groups.items()}:
        E('aethernet groups differ from travel/aetherytes.json')
    want_gaps = sorted(r['aetheryteId'] for r in rows if not r['placement'] or not r['arrival'])
    if sorted(g['aetheryteId'] for g in t['gaps']) != want_gaps:
        E('gap list != rows without placement or arrival')
    if not all(g['missing'] for g in t['gaps']):
        E('gap row without a reason')
    c = t['counts']
    if c != dict(rows=len(rows), withPlacement=sum(1 for x in rows if x['placement']), teleportListed=sum(1 for x in rows if x['teleportListed']),
                 shards=sum(1 for x in rows if x['kind'] == 'aethernet-shard'), gaps=len(t['gaps'])):
        E('counts disagree with the rows')
    tc = tc_names(ids)
    if tc is None:
        notes.append('SKIP TC sheet names (E27_TC_EXD unset or unavailable)')
    else:
        for r in rows:
            s = tc.get(r['aetheryteId'])
            if s is None or s['name'] != r['name'] or s['aethernetName'] != r['aethernetName'] or s['territory'] != r['territory']:
                E('%d: name/aethernetName/territory not verbatim from the TC Aetheryte/PlaceName sheets (%r vs %r)' % (r['aetheryteId'], r['name'], s))
        notes.append('TC names verbatim for %d rows' % len(rows))
    notes.append('counts %s' % c)
    return errors, notes


def main(argv):
    table = Path(argv[argv.index('--table') + 1]) if '--table' in argv else DEFAULT_TABLE
    errors, notes = check(table)
    if '--json' in argv:
        print(json.dumps({'errors': errors, 'notes': notes}, ensure_ascii=False, indent=1))
    else:
        for n in notes:
            print('ok  ', n)
        for e in errors:
            print('FAIL', e)
        print('%d error(s)' % len(errors))
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
