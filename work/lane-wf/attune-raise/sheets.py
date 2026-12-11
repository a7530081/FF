# sheets.py: read-only lookups in installed TC sheets (Status rows for raise prompt / weakness / brink / transcendent; Addon/LogMessage text).
import sys
from pathlib import Path
sys.path.insert(0, 'D:/Download/remake/tools/job_audit')
from local_excel import read_sheet
EXD = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
SCHEMA = Path('D:/Download/remake/work/world-evidence-pack/v2/research_completion/combat_stats/repositories/xivdev__EXDSchema/source')
def sheet(name, schema=True, rows=None):
    try: return read_sheet(EXD, name, SCHEMA if schema else None, row_ids=rows)
    except ValueError: return read_sheet(EXD, name, None, row_ids=rows)
def show(name, rows):
    sh = sheet(name, rows=set(rows)); cols = sorted(sh.columns, key=lambda c: c['offset'])
    for r in rows:
        row = sh.rows.get(r)
        print(name, r, '; '.join('%s@%#x=%s' % (c['name'], c['offset'], row.get(c['name'])) for c in cols if row and row.get(c['name']) not in (0,'',False,None)))
sys.stdout.reconfigure(encoding="utf-8")
if __name__ == '__main__':
    show('Status', [43, 44, 148, 1140, 418, 2648, 2656])
    st = sheet('Status')
    for rid, row in st.rows.items():
        n = str(row.get('Name'))
        if any(k in n for k in ('復活', '衰弱', '瀕死')): print(rid, n, str(row.get('Description'))[:60])
    show('Addon', [0x128b, 0x1521])
    show('LogMessage', [0x1e41])
