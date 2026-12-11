# scratch: bounded read of LogMessage rows 560 / 7745 from the existing TC export (read-only)
import sys
from pathlib import Path
root = Path(sys.argv[1]); sys.path.insert(0, str(root / 'tools' / 'job_audit'))
from local_excel import read_sheet, decode_text
exd = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
s = read_sheet(exd, 'LogMessage', row_ids={560, 7745, 579})
out = open(sys.argv[2], "w", encoding="utf-8")
for k in sorted(s.rows):
    vals = [v for v in s.rows[k].values() if isinstance(v, str) and v]
    print(k, [bytes.fromhex(v).decode('utf-8', 'replace') if all(c in '0123456789abcdef' for c in v) and len(v) % 2 == 0 else v for v in vals], file=out)
