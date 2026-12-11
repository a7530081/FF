"""lane-leves shared loaders (read-only inputs).  Run: python -I -B <script>.  Writes only under work/lane-leves/."""
from __future__ import annotations
import json, sys
from pathlib import Path
ROOT = Path("D:/Download/remake")
LANE = ROOT / "work/lane-leves"
OUT = LANE / "out"
SCH = LANE / "schemas"   # EXDSchema ymls copied from work/world-evidence-pack (untrusted data; validated by column count vs local EXH)
EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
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

_cache = {}
def sheet(name, want=None):
    key = (name, tuple(sorted(want)) if want else None)
    if key not in _cache:
        _cache[key] = S.read(EXD, name, SCH / (name + ".yml"), want=want)
    return _cache[key]

PINNED = {
    "ENpcResident": ROOT / "tools/engine_route/town_schemas/ENpcResident.yml",
    "ENpcBase": ROOT / "tools/engine_route/town_schemas/ENpcBase.yml",
    "Level": ROOT / "tools/engine_route/town_schemas/Level.yml",
    "BNpcName": ROOT / "state/test-work/story-schemas/BNpcName.yml",
    "PlaceName": ROOT / "state/test-work/story-schemas/PlaceName.yml",
    "TerritoryType": ROOT / "state/test-work/story-schemas/TerritoryType.yml",
    "JournalGenre": ROOT / "state/test-work/story-schemas/JournalGenre.yml",
    "ExVersion": ROOT / "state/test-work/story-schemas/ExVersion.yml",
    "Quest": ROOT / "state/test-work/story-schemas/04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml",
}

def sheet(name, want=None):
    key = (name, tuple(sorted(want)) if want else None)
    if key not in _cache:
        sf = PINNED.get(name) or (SCH / (name + ".yml"))
        _cache[key] = S.read(EXD, name, sf, want=want)
    return _cache[key]
