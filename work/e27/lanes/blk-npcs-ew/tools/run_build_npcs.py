"""blk-npcs-ew step 2: run the project's own tools/territory/npcs/build_npcs.py (WP04 data half) on the bgs of <work>/terr.json,
with its inputs/outputs redirected to the work dir (no write to data/ or state/).  Overrides (module globals only, code untouched):
CACHE -> <work>/cache, OUT -> <work>/territories-npcs, S.EXPANDED -> <work>/schemas_expanded, BGS -> {bg: primary TerritoryType}, SUBSET=True.
Usage: python -I -B -X utf8 run_build_npcs.py <work_dir> [bg,bg,...]
"""
import json, sys, collections
from pathlib import Path
ROOT = Path("D:/Download/remake")
work = Path(sys.argv[1]).resolve()
only = sys.argv[2].split(",") if len(sys.argv) > 2 else None
sys.argv = [sys.argv[0]]
sys.path.insert(0, str(ROOT / "tools/territory/npcs"))
sys.path.insert(0, str(ROOT / "tools/job_audit"))
import build_npcs as B  # noqa: E402
import local_excel as LE  # noqa: E402

terr = json.load(open(work / "terr.json", encoding="utf8"))
rows = LE.read_sheet(B.EXD, "TerritoryType", None).rows
by_path = collections.defaultdict(list)
for k, r in rows.items():
    by_path[r["Column1"]].append(k)
bgs = {}
for t, v in terr.items():
    name = v["bgPath"].rsplit("/level/", 1)[0].rsplit("/", 1)[1]
    ids = by_path[v["bgPath"]]
    same = [i for i in ids if rows[i]["Column0"] == name]
    bgs[name] = min(same) if same else min(ids)
if only:
    bgs = {k: bgs[k] for k in only}
B.CACHE = work / "cache"
B.OUT = work / "territories-npcs"
B.OUT.mkdir(parents=True, exist_ok=True)
if not (B.OUT / "index.json").exists():
    (B.OUT / "index.json").write_text(json.dumps({"territories": {}}), encoding="utf-8")
B.S.EXPANDED = work / "schemas_expanded"
B.BGS = bgs
B.SUBSET = True
print("bgs", bgs, flush=True)
B.main()
