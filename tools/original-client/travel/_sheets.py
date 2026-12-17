"""Read-only TC sheet access for the travel lane. Same logic as tools/territory/transport/_sheets.py but the
expanded schema directory is inside work/lane-travel/build (the live tools dir is never written)."""
from __future__ import annotations
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "tools" / "job_audit"))
from local_excel import read_sheet  # noqa: E402
EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
SRC_DIRS = [ROOT / "tools/territory/transport/schemas_src", ROOT / "tools/territory/npcs/schemas_src", ROOT / "tools/engine_route/travel_schemas", ROOT / "work/world-evidence-pack/v2/research_completion/combat_stats/repositories/xivdev__EXDSchema/source"]
EXPANDED = ROOT / "work" / "lane-travel" / "build" / "schemas_expanded"
STATUS = {}

def expand(text):
    names, blocks, cur = [], [], None
    for line in text.splitlines():
        if line.startswith("  - name: "):
            cur = [line]; blocks.append(cur)
        elif cur is not None and line.startswith("   "):
            cur.append(line)
    for b in blocks:
        name = b[0][len("  - name: "):].strip()
        count = next((int(l.split(":")[1]) for l in b if l.startswith("    count:")), None)
        sub = [l.split(": ", 1)[1].strip() for l in b if l.startswith("      - name: ")]
        if count is None: names.append(name)
        elif sub: names += [f"{name}{k}_{s}" for k in range(count) for s in sub]
        else: names += [f"{name}{k}" for k in range(count)]
    return names

def read(sheet, row_ids=None, named=True):
    schema = None
    src = next((d / f"{sheet}.yml" for d in SRC_DIRS if (d / f"{sheet}.yml").exists()), None) if named else None
    if src is not None:
        EXPANDED.mkdir(parents=True, exist_ok=True)
        body = chr(10).join(f"  - name: {n}" for n in expand(src.read_text("utf-8"))) + chr(10)
        (EXPANDED / f"{sheet}.yml").write_text(body, "utf-8")
        schema = EXPANDED
    try:
        s = read_sheet(EXD, sheet, schema, row_ids=row_ids); STATUS[sheet] = "schema" if schema else "unnamed"
    except ValueError as e:
        if "Schema mismatch" not in str(e): raise
        s = read_sheet(EXD, sheet, None, row_ids=row_ids); STATUS[sheet] = "unnamed (" + str(e) + ")"
    return s
