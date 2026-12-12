"""Check whether either local fashion sheet provides an equipment-to-score relation."""
import json, sys
from pathlib import Path
here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[1]))
from native import read,Exh

result = []
for sheet, expected in [("FashionCheckWeeklyTheme",495),("FashionCheckThemeCategory",260)]:
    h=Exh(sheet)
    assert h.cols == [(0,0)]
    rows=read(sheet,[0])
    assert len(rows)==expected
    result.append({"sheet":sheet,"rows":len(rows),"columns":[{"type":"string","offset":0}],
                   "example":{"id":1,"value":rows[1][0]}})
print(json.dumps(result,ensure_ascii=False,indent=2))
