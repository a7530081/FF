# sheet helper (read-only TC tables)
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'tools' / 'job_audit'))
from local_excel import read_sheet
ROOT = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
def sheet(name, rows=None):
    return read_sheet(ROOT, name, None, row_ids=set(rows) if rows else None)
def find(name, needle):
    sh = sheet(name)
    out = []
    for rid, row in sh.rows.items():
        for k, v in row.items():
            if isinstance(v, str) and needle in v:
                out.append((rid, k, v))
    return out
if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    for r in find(sys.argv[1], sys.argv[2]):
        print(r)
