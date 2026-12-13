"""Shared helpers of the e27 doh-BSM lane (read-only on every project file and on the install tables).

ROOT = the repo root (env E27_BSM_ROOT overrides; tests point it at a scratch checkout).
Sheets are read through tools/job_audit/local_excel.py with the R10 catalog schema as a column-NAME clue only: a sheet is used when
the sha256 of its EXH equals the schema's header_sha256 and every column's physical offset/type equals the schema's (same rule as
work/codex/systems/crafting/extract.py). Without the install tables (`have_sheets()` False) the callers skip only the sheet checks.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(os.environ.get("E27_BSM_ROOT") or Path(__file__).resolve().parents[2])
INSTALL = Path(os.environ.get("E27_BSM_INSTALL") or os.environ.get("E27_TC") or ROOT.resolve().parent / "FINAL FANTASY XIV TC")
EXD = INSTALL / "素材提取/named_tables/exd"
SCHEMA = INSTALL / "FFXIV_TW73_R10_2026-12-10/legacy/r6/catalog/schema"
QUESTS = ROOT / "data/original-client/quests"
OUTDIR = Path(os.environ.get("E27_BSM_DATA") or (QUESTS / "e27-doh-BSM"))

CHAIN = [65827, 65828, 65829, 65830, 65831, 65832, 65833, 65834, 65835, 65836, 65837, 65838]
JOIN = 65721            # 如何加入鍛造師行會 (guild-join prerequisite of 65827, not in the BSM chain)
LV50_BLOCKED = [67543]  # Lv50 follow-up (Ishgard), listed with its blocker only
BSM_CLASSJOB = 9
BSM_CRAFTTYPE = 1       # CraftType row 1 = 鍛造; ClassJob.DohDolJobIndex of BSM = 1 (checked)


def jload(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def jdump(obj, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")


def have_sheets():
    return (EXD / "Recipe.exh").exists() and (SCHEMA / "Recipe.json").exists()


_LE = None


def _read_sheet():
    global _LE
    if _LE is None:
        sys.path.insert(0, str(ROOT / "tools/job_audit"))
        import local_excel  # noqa: E402
        _LE = local_excel.read_sheet
    return _LE


def table(name, keys=None, ids=None):
    """name -> {row id: {field: value}} for the requested fields (all fields when keys is None)."""
    layout = json.loads((SCHEMA / (name + ".json")).read_bytes())
    header = hashlib.sha256((EXD / (name + ".exh")).read_bytes()).hexdigest()
    if header != layout["header_sha256"]:
        raise ValueError("EXH differs from the schema: " + name)
    fields = {f["name"]: f for f in layout["fields"] if keys is None or f["name"] in keys}
    if keys is not None and set(fields) != set(keys):
        raise ValueError((name, set(keys) - set(fields)))
    sheet = _read_sheet()(EXD, name, row_ids=ids, source_columns={f["original_index"] for f in fields.values()})
    physical = {c["sourceColumn"]: c for c in sheet.columns}
    mapping = {}
    for key, f in fields.items():
        c = physical[f["original_index"]]
        if (c["offset"], c["type"]) != (f["original_offset"], f["original_type_code"]):
            raise ValueError(("layout", name, key))
        mapping[key] = c["name"]
    return {i: {k: d[v] for k, v in mapping.items()} for i, d in sheet.rows.items()}
