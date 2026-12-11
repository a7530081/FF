"""Shared helpers of lane-world-data (read-only inputs, writes only under work/lane-world-data/)."""
import json, sys, collections
from pathlib import Path
ROOT = Path("D:/Download/remake")
LANE = ROOT / "work/lane-world-data"
OUT = LANE / "out"
BUILD = LANE / "build"
EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
sys.dont_write_bytecode = True


def jl(p):
    return json.load(open(p, encoding="utf8"))


def jd(obj, p, indent=None):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=indent, separators=(",", ":") if indent is None else None)


_level = None


def level_rows():
    """Level sheet rows (TC): dict id -> dict(x,y,z,yaw,radius,type,object,territory,map,eventId). Cached in build/level.json."""
    global _level
    if _level is None:
        L = jl(BUILD / "level.json")
        _level = {r[0]: dict(x=r[1], y=r[2], z=r[3], yaw=r[4], radius=r[5], type=r[6], object=r[7], territory=r[8], map=r[9], eventId=r[10]) for r in L}
    return _level


def level_by(territory=None, typ=None):
    return [(k, r) for k, r in level_rows().items() if (territory is None or r["territory"] == territory) and (typ is None or r["type"] == typ)]


def r4(x):
    return round(x, 4)
