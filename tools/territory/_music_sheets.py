"""Sheet helpers for the territory music pipeline (kept separate from tools/job_audit/local_excel.py).

Adds a subrow-capable reader (BGMSwitch) and fixed column names for the music sheets.
The TC EXH column order is the physical offset order; names below are by that order
(`Column<N>`), documented against SaintCoinach/EXDSchema field order and cross-checked
with data (see docs/territory-music.md).
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/job_audit"))
from local_excel import FORMATS, decode_text, fingerprint, read_sheet  # noqa: E402

EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")

# Names for physical-order columns (ColumnN) of each music sheet.
BGMSITUATION = ["Daytime", "Night", "Battle", "Daybreak", "Twilight"]            # u16 BGM ids
BGM_COLS = {"Column0": "File", "Column1": "DisableRestartResetTime", "Column2": "Priority", "Column3": "SpecialMode",
            "Column4": "DisableRestartTimeOut", "Column5": "DisableRestart", "Column6": "PassEnd"}
BGMSWITCH_COLS = ["Quest", "BGM", "ConditionType", "Unknown"]                     # by source column 1,3,0,2 see below


def read_subrow_sheet(root: Path, name: str):
    """Read a subrow sheet: returns ({row_id: {subrow_id: {sourceColumn: value}}}, columns, sources)."""
    header_path = root / (name + ".exh")
    header = header_path.read_bytes()
    if header[:4] != b"EXHF":
        raise ValueError("bad EXH " + name)
    fixed = struct.unpack_from(">H", header, 6)[0]
    ncol, npage, nlang = struct.unpack_from(">HHH", header, 8)
    raw = list(struct.iter_unpack(">HH", header[32:32 + 4 * ncol]))
    columns = [{"sourceColumn": i, "type": t, "offset": o} for i, (t, o) in enumerate(raw)]
    pages = [struct.unpack_from(">I", header, 32 + ncol * 4 + i * 8)[0] for i in range(npage)]
    sources = [fingerprint(header_path)]
    rows = {}
    for page in pages:
        path = root / f"{name}_{page}.exd"
        data = path.read_bytes()
        sources.append(fingerprint(path))
        isz = struct.unpack_from(">I", data, 8)[0]
        for rid, off in struct.iter_unpack(">II", data[32:32 + isz]):
            length, nsub = struct.unpack_from(">IH", data, off)
            body = data[off + 6: off + 6 + length]
            stride = 2 + fixed
            subs = {}
            for s in range(nsub):
                chunk = body[s * stride:(s + 1) * stride]
                if len(chunk) < stride:
                    raise ValueError(f"truncated subrow {name} {rid}/{s}")
                sid = struct.unpack_from(">H", chunk, 0)[0]
                vals = {}
                for c in columns:
                    if c["type"] == 0 or c["type"] > 11:
                        raise ValueError("unsupported column type in subrow reader")
                    vals[c["sourceColumn"]] = struct.unpack_from(FORMATS[c["type"]], chunk, 2 + c["offset"])[0]
                subs[sid] = vals
            rows[rid] = subs
    return rows, columns, sources


def named(row: dict, names: list[str]) -> dict:
    return {n: row[f"Column{i}"] for i, n in enumerate(names)}
