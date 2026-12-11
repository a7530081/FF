"""Shared loaders for the lane-msq builder and checker (read-only inputs).

Run every script with: C:/Users/a7530081/AppData/Local/Programs/Python/Python312/python.exe -I -B <script>
Writes only under work/lane-msq/.
"""
from __future__ import annotations
import json
import re
import sys
from pathlib import Path

ROOT = Path("D:/Download/remake")
LANE = ROOT / "work/lane-msq"
OUT = LANE / "out"
EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
SD = ROOT / "state/test-work/story-schemas"
QUEST_SCHEMA = SD / "04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml"
ENPC_SCHEMA = ROOT / "tools/engine_route/town_schemas/ENpcResident.yml"
LEVEL_SCHEMA = ROOT / "tools/engine_route/town_schemas/Level.yml"
DQ = ROOT / "data/original-client/quests"

sys.path.insert(0, str(ROOT / "tools/story"))
sys.path.insert(0, str(ROOT / "tools/job_audit"))
import _msq_schema as S  # noqa: E402


def jload(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def jdump(obj, p, indent=1):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=indent)


# ---------------------------------------------------------------- SeString references (sheet tier)
def _int_expr(b: bytes, i: int):
    """SeString integer expression -> (value, next index). 1..0xCF = value+1 ; 0xF0..0xFE = flagged big-endian bytes."""
    t = b[i]
    i += 1
    if 1 <= t <= 0xCF:
        return t - 1, i
    if t >= 0xF0:
        v = 0
        for bit in (8, 4, 2, 1):
            if (t + 1) & bit:
                v = (v << 8) | b[i]
                i += 1
        return v, i
    return None, i


def sheet_refs(raw_hex: str):
    """Macro 0x28 (sheet lookup: string expr 0xFF len name, then row expr) in a raw TC SeString -> [(sheet, row)]. Sheet tier: bytes of the TC text row."""
    raw = bytes.fromhex(raw_hex or "")
    out, i = [], 0
    while i < len(raw):
        if raw[i] != 2:
            i += 1
            continue
        macro, ln = raw[i + 1], raw[i + 2]
        i += 3
        if ln < 0xD0:
            cnt = ln - 1
        elif ln >= 0xF0:
            cnt = 0
            for bit in (8, 4, 2, 1):
                cnt <<= 8
                if (ln + 1) & bit:
                    cnt += raw[i]
                    i += 1
        else:
            cnt = 0
        end = i + cnt
        if macro == 0x28 and raw[i] == 0xFF:
            n = raw[i + 1] - 1
            name = raw[i + 2:i + 2 + n].decode("ascii", "replace")
            row, _ = _int_expr(raw, i + 2 + n)
            if row is not None:
                out.append((name, row))
        i = end + 1
    return out


def todo_index(key: str):
    m = re.search(r"_TODO_(\d\d)$", key)
    return int(m.group(1)) if m else None


def bg_code(bg_path: str):
    m = re.search(r"/([a-z0-9]+)/level/", bg_path or "")
    return m.group(1) if m else None
