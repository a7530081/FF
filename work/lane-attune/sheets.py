# sheets.py: the rows this lane needs, from the installed TC named tables (read only). Columns are printed with physical offset
# so they can be matched against the exe's row reads (EventAction +4/+6/+8/+0xc, Item, ItemAction, Action, Aetheryte).
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools' / 'job_audit'))
from local_excel import read_sheet

ROOT = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
SCHEMA = Path(__file__).resolve().parents[1] / 'world-evidence-pack/v2/research_completion/combat_stats/repositories/xivdev__EXDSchema/source'


def show(name, rows, schema=True):
    try:
        sh = read_sheet(ROOT, name, SCHEMA if schema else None, row_ids=set(rows))
    except ValueError as e:
        print('%s schema problem (%s): raw columns' % (name, e))
        sh = read_sheet(ROOT, name, None, row_ids=set(rows))
    cols = sorted(sh.columns, key=lambda c: c['offset'])
    print('==== %s (%d columns)' % (name, len(sh.columns)))
    for r in rows:
        row = sh.rows.get(r)
        if row is None:
            print('  row %d: missing' % r)
            continue
        vals = []
        for c in cols:
            v = row.get(c['name'])
            if v in (0, '', False, None):
                continue
            vals.append('%s@%#x=%s' % (c['name'], c['offset'], v if not isinstance(v, bytes) else v[:40]))
        print('  row %d: %s' % (r, '; '.join(vals)))


if __name__ == '__main__':
    show('EventAction', [1, 2, 3, 4, 5, 18, 19, 20, 21])
    show('Item', [4551, 4552, 4650, 4554])
    show('ItemAction', [])
