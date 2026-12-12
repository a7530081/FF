"""Derive a scratch-redirected copy of tools/territory/npcs/build_npcs.py (the generator of data/territories/npcs/<bg>.json that the 2.0 files
data/original-client/npcs/<T>.json are projected from). Changes (all mechanical, listed in STATUS.md):
  CACHE, OUT, S.EXPANDED, BGS come from env/arg (scratch), the collision gate-report is optional (reach = {} -> reachable.evaluated=false).
Usage: python -I -B -X utf8 make_builder.py <out.py>"""
import sys
from pathlib import Path
src = Path("D:/Download/remake/tools/territory/npcs/build_npcs.py").read_text(encoding="utf8")
def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (a, src.count(a))
    src = src.replace(a, b)
rep('HERE = Path(__file__).resolve().parent', 'import os, json as _j\nSCR = Path(os.environ["BLK_SCRATCH"])\nHERE = Path("D:/Download/remake/tools/territory/npcs")')
rep('CACHE = ROOT / "state/conversion-cache/territories"', 'CACHE = SCR / "cache"')
rep('OUT = ROOT / "data/territories/npcs"', 'OUT = SCR / "npc-src"')
rep('S.EXPANDED = HERE / "schemas_expanded"', 'S.EXPANDED = SCR / "schemas_expanded"')
rep('BGS = {"w1t1": 130, "w1t2": 131, "w1f1": 140, "w1f2": 141}', 'BGS = {"w1t1": 130, "w1t2": 131, "w1f1": 140, "w1f2": 141}\nEXTRA_BGS = {}')
# the original EXTRA_BGS assignment follows; merge ours after it
rep('SUBSET = False\nif "--bgs" in sys.argv:', 'EXTRA_BGS.update({k: int(v) for k, v in _j.loads(os.environ["BLK_BGS"]).items()})\nSUBSET = False\nif "--bgs" in sys.argv:')
rep('gate = json.loads((CACHE / bg / "collision/gate-report.json").read_text("utf-8"))["variants"][0]\n        reach = {p["row"]: p for p in gate["levelPoints"] if p["type"] == 1008}',
    'gp = CACHE / bg / "collision/gate-report.json"\n        reach = {p["row"]: p for p in json.loads(gp.read_text("utf-8"))["variants"][0]["levelPoints"] if p["type"] == 1008} if gp.exists() else {}')
Path(sys.argv[1]).write_text(src, encoding="utf8")
print("ok")
