"""Shared read-only loaders for the e27 open-guildhest lane (DATA ONLY; writes nothing).

REPO_ROOT env (default: three levels above this folder) points at the repo.
Sheets are read with tools/story/_msq_schema.py from the installed TC export (read-only).
Run with: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8
"""
from __future__ import annotations

import glob
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path(os.environ.get("REPO_ROOT") or HERE.parents[2])
TC = Path(os.environ.get("E27_TC") or REPO.parent / "FINAL FANTASY XIV TC")
EXD = Path(os.environ.get("E27_EXD") or os.environ.get("TC_EXD") or TC / "素材提取/named_tables/exd").resolve()
SCHEMAS = REPO / "state/test-work/story-schemas"
ENPC_SCHEMA = REPO / "tools/engine_route/town_schemas/ENpcResident.yml"

# GuildOrder row n <-> ContentFinderCondition row 41+n: INFERRED (no linking column read); the checker backs it with keyword cross-checks.
CFC_FIRST, CFC_LAST = 42, 55
ROW_OF_CFC = {c: c - 41 for c in range(CFC_FIRST, CFC_LAST + 1)}

# bg prefix of the territory -> field captain city (INFERRED from the officer variant per row, MEASURED per row in the table)
BG_REGION = {"s1": "limsa", "f1": "gridania", "w1": "uldah", "r1": "coerthas", "l1": "mor-dhona"}


def jload(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def sheets():
    sys.path.insert(0, str(REPO / "tools/story"))
    import _msq_schema as S  # noqa: E402
    return S


def read_sheet(name, rows=None, schema=None):
    S = sheets()
    sc = None if schema is None else (SCHEMAS / schema if not Path(schema).is_absolute() else Path(schema))
    return S.read(EXD, name, sc, rows=rows)


def clean(row):
    return {k: v for k, v in row.items() if not k.endswith("RawHex")}


def npc_placements(ids):
    """enpcBaseId -> list of placements found in data/original-client/npcs/*.json (client layout)."""
    out = {i: [] for i in ids}
    for f in sorted(glob.glob(str(REPO / "data/original-client/npcs/*.json"))):
        try:
            d = jload(f)
        except Exception:
            continue
        terr = Path(f).stem
        for n in d.get("npcs", []):
            if n.get("enpcBaseId") in out:
                out[n["enpcBaseId"]].append({
                    "territory": int(terr) if terr.isdigit() else terr, "instanceId": n.get("instanceId"), "layer": n.get("layer"),
                    "position": n.get("position"), "yaw": n.get("yaw"), "spawnPolicy": (n.get("spawn") or {}).get("policy"),
                    "handlers": [{"kind": h.get("kind"), "handlerId": h.get("handlerId"), "questId": h.get("questId")} for h in n.get("handlers", [])]})
    return out
