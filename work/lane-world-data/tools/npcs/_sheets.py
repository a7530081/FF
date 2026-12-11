"""Named reads of TC sheets (named_tables/exd) with EXDSchema (xivdev/EXDSchema, branch latest, retrieved 2026-12-05).

EXDSchema lists fields in physical-offset order and local_excel.read_sheet sorts the EXH columns the same way,
so names align by position. Arrays are expanded here. A sheet whose expanded field count differs from the TC
column count is read with Column<N> names instead (reported in SHEET_STATUS).
"""
from __future__ import annotations
import re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, "D:/Download/remake/tools/job_audit")
from local_excel import read_sheet  # noqa: E402

EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
SRC = HERE / "schemas_src"
EXPANDED = HERE / "schemas_expanded"
SHEET_STATUS: dict[str, str] = {}


def expand(text: str) -> list[str]:
    names, lines, i = [], text.splitlines(), 0
    # top-level field blocks start with exactly two spaces
    blocks, cur = [], None
    for line in lines:
        if line.startswith("  - name: "):
            cur = [line]; blocks.append(cur)
        elif cur is not None and line.startswith("   "):
            cur.append(line)
    for b in blocks:
        name = b[0][len("  - name: "):].strip()
        count = next((int(l.split(":")[1]) for l in b if l.startswith("    count:")), None)
        sub = [l.split(": ", 1)[1].strip() for l in b if l.startswith("      - name: ")]
        if count is None:
            names.append(name)
        elif sub:
            names += [f"{name}{k}_{s}" for k in range(count) for s in sub]
        else:
            names += [f"{name}{k}" for k in range(count)]
    return names


def prepare(sheet: str) -> Path:
    EXPANDED.mkdir(exist_ok=True)
    src = SRC / f"{sheet}.yml"
    (EXPANDED / f"{sheet}.yml").write_text("\n".join(f"  - name: {n}" for n in expand(src.read_text("utf-8"))) + "\n", "utf-8")
    return EXPANDED


def read(sheet: str, row_ids=None):
    try:
        s = read_sheet(EXD, sheet, prepare(sheet), row_ids=row_ids)
        SHEET_STATUS[sheet] = "schema"
    except ValueError as e:
        if "Schema mismatch" not in str(e):
            raise
        s = read_sheet(EXD, sheet, None, row_ids=row_ids)
        SHEET_STATUS[sheet] = "unnamed (" + str(e) + ")"
    return s
