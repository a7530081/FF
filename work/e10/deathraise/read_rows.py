# scratch: bounded read of a few already-exported TC sheet rows (read-only; no extraction)
import sys
from pathlib import Path
root = Path(sys.argv[1])
sys.path.insert(0, str(root / 'tools' / 'job_audit'))
from local_excel import read_sheet
exd = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
at = read_sheet(exd, 'ActionTimeline', root / 'tools' / 'job_audit' / 'schemas', row_ids={72, 73, 74, 75, 76, 77, 78})
for k in sorted(at.rows):
    r = at.rows[k]; print('ActionTimeline', k, {n: v for n, v in r.items() if isinstance(v, str) and v} or r)
st = read_sheet(exd, 'Status', row_ids={43, 44, 148, 1140, 2648})
for k in sorted(st.rows):
    print('Status', k, [v for v in list(st.rows[k].values()) if isinstance(v, str)][:2])
