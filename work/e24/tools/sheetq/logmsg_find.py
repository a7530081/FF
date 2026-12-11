import sys
sys.path.insert(0, 'D:/Download/remake/work/original-client-run/sheets')
from pathlib import Path
from _s import EXD
from local_excel import read_sheet
sys.stdout.reconfigure(encoding='utf-8')
pats = sys.argv[1:]
r = read_sheet(EXD, 'LogMessage', Path("D:/Download/remake/state/test-work/story-schemas")).rows
for i, row in sorted(r.items()):
    txt = ' | '.join(str(v) for v in row.values() if isinstance(v, str) and v)
    if any(p in txt for p in pats):
        print(i, {k: v for k, v in row.items() if v not in (0, False, '', None)})
