"""Read-only sheet helper (copied from the doh-ALC lane scratch helper; same validation as work/codex/systems/crafting/extract.py (same validation as work/codex/systems/crafting/extract.py:
EXH sha256 against the R10 schema header hash, physical offset/type per field, then names)."""
from pathlib import Path
import hashlib, json, os, sys
def _repo():
    for p in Path(__file__).resolve().parents:
        if (p / "AGENTS.md").exists() and (p / "tools/job_audit").exists():
            return p
    raise RuntimeError("repo root not found")
REPO = _repo()
sys.path.insert(0, str(REPO / "tools/job_audit"))
from local_excel import read_sheet
INSTALL = Path(os.environ.get("E27_TC") or REPO.parent / "FINAL FANTASY XIV TC")
DEFAULT_EXD = INSTALL / "素材提取/named_tables/exd"
DEFAULT_SCHEMA = INSTALL / "FFXIV_TW73_R10_2026-12-10/legacy/r6/catalog/schema"
HEADERS = {}
def table(name, keys, ids=None):
    # E27_EXD / E27_SCHEMA override the default read-only install-folder locations (blank = default)
    ASSETS = Path(os.environ.get("E27_EXD", "").strip() or DEFAULT_EXD)
    SCHEMA = Path(os.environ.get("E27_SCHEMA", "").strip() or DEFAULT_SCHEMA)
    layout = json.loads((SCHEMA / (name + ".json")).read_bytes())
    h = hashlib.sha256((ASSETS / (name + ".exh")).read_bytes()).hexdigest()
    if h != layout["header_sha256"]:
        raise ValueError("EXH differs: " + name)
    fields = {f["name"]: f for f in layout["fields"] if f["name"] in keys}
    if fields.keys() != set(keys):
        raise ValueError((name, set(keys) - fields.keys()))
    sheet = read_sheet(ASSETS, name, row_ids=None if ids is None else set(ids),
                       source_columns={f["original_index"] for f in fields.values()})
    phys = {c["sourceColumn"]: c for c in sheet.columns}
    mp = {}
    for k, f in fields.items():
        c = phys[f["original_index"]]
        if (c["offset"], c["type"]) != (f["original_offset"], f["original_type_code"]):
            raise ValueError((name, k))
        mp[k] = c["name"]
    HEADERS[name] = h
    return {i: {k: d[v] for k, v in mp.items()} for i, d in sheet.rows.items()}
