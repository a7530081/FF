# usage: sheet_rows.py Sheet id[,id...]  (reads local TC exd read-only)
import sys
from pathlib import Path
root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / 'tools' / 'job_audit'))
from local_excel import read_sheet
exd = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
name = sys.argv[1]
ids = set()
for part in sys.argv[2].split(','):
    if '-' in part:
        a, b = part.split('-'); ids |= set(range(int(a), int(b) + 1))
    else:
        ids.add(int(part))
s = read_sheet(exd, name, row_ids=ids)
for k in sorted(s.rows):
    r = s.rows[k]
    out = {n: (bytes.fromhex(r[n + "RawHex"]).decode("utf-8", "replace") if n + "RawHex" in r else v) for n, v in r.items() if not n.endswith("RawHex") and v not in (0, "", False, None)}
    print(name, k, out)
