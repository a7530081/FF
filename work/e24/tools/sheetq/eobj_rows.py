import sys, json
sys.path.insert(0, 'D:/Download/remake/work/original-client-run/sheets')
from pathlib import Path
from _s import EXD
from local_excel import read_sheet
sys.stdout.reconfigure(encoding='utf-8')
ids = [2000139,2000700,2000213,2000214,2000215,2000216,2000217,2000225,2000227,2000231,2000232,2000236,2000235,2000255,2000256,2000250,2000223,2000405,2000406,2000211,2000182,2000222,2000260]
r = read_sheet(EXD, 'EObj', Path("D:/Download/remake/state/test-work/story-schemas"), row_ids=set(ids)).rows
for i in ids:
    row = r.get(i)
    print(i, {k: v for k, v in (row or {}).items() if v not in (0, False, '', None)})
