# scan LogMessage / Addon rows for given substrings (read-only local TC exd)
import sys
from pathlib import Path
root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / 'tools' / 'job_audit'))
from local_excel import read_sheet
exd = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
sheet = sys.argv[1]; needles = sys.argv[2:]
s = read_sheet(exd, sheet)
for k in sorted(s.rows):
    r = s.rows[k]
    h = r.get('Column0RawHex')
    if not h: continue
    t = bytes.fromhex(h).decode('utf-8', 'replace')
    if all(n in t for n in needles):
        print(k, repr(t)[:220])
