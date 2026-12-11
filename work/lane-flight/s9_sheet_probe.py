# Probe the small flight-related TC sheets (read-only, project reader tools/job_audit/local_excel.py; no extraction).
# Prints column index -> (EXH type, byte offset) and a few rows, so offsets used by the exe can be matched to columns.
import sys, struct
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, 'D:/Download/remake/tools/job_audit')
from local_excel import read_sheet
EXD = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')


def cols(name):
    h = (EXD / (name + '.exh')).read_bytes()
    n = struct.unpack_from('>H', h, 8)[0]
    raw = list(struct.iter_unpack('>HH', h[32:32 + 4 * n]))
    phys = sorted(enumerate(raw), key=lambda it: (it[1][1], it[1][0]))
    return [(i, src, t, off) for i, (src, (t, off)) in enumerate(phys)]


def show(name, ids=None, limit=12):
    c = cols(name)
    print(f'== {name}: {len(c)} cols:', ' '.join(f'C{i}:t{t:#x}@{off:#x}' for i, s, t, off in c))
    s = read_sheet(EXD, name, None)
    keys = sorted(s.rows)
    print(f'   rows {len(keys)} first {keys[:5]} last {keys[-3:]}')
    for k in (ids or keys[:limit]):
        r = s.rows.get(k)
        if r is None:
            continue
        print('  ', k, {a: b for a, b in r.items() if not a.endswith('RawHex') and b not in (0, False, '', None)})
    return s


if __name__ == '__main__':
    for n in sys.argv[1:]:
        show(n, limit=40 if n != 'AetherCurrent' else 8)
