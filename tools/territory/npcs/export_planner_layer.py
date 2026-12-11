"""Phase 2 (2026-12-05): export `<bg>/level/planner.lgb` of the packs that have one into
state/conversion-cache/territories/<bg>/scene/layers/planner.json (same SceneBridge --full-markers output as the other layer files).

The scene cache never read planner.lgb (build_scene.py LAYER_FILES = bg, planevent, planmap, planlive).  It carries the 2.x quest actors of
the Limsa, Gridania and Black Shroud/La Noscea fields and towns (e.g. 加爾弗里德 of MSQ 65737 stands only here), which are absent from the other files.
build_npcs.py reads it as layer file `planner`; no other cache file is changed.
Run: python -I -X utf8 tools/territory/npcs/export_planner_layer.py [bg ...]
"""
import json, sqlite3, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/territory"))
sys.path.insert(0, str(ROOT / "tools/asset_formats"))
import build_scene as B          # noqa: E402

CACHE = ROOT / "state/conversion-cache/territories"


def indexed(path):
    db = sqlite3.connect("file:D:/Download/nj4h96/index/assets.sqlite?mode=ro", uri=True)   # short query, closed at once (access rule)
    try:
        return db.execute("select 1 from assets where game_path=? limit 1", (path,)).fetchone() is not None
    finally:
        db.close()


def main(bgs):
    for bg in bgs:
        scene = CACHE / bg / "scene"
        m = json.loads((scene / "markers.json").read_text("utf-8"))
        lgb = f"{m['bg']}/level/planner.lgb"
        if not indexed(lgb):
            print(bg, "no planner.lgb"); continue
        doc, how = B.scene_layer(lgb, scene / "layers" / "planner.json")
        npcs = [x for x in doc["markers"] if x["type"] == "EventNPC"]
        print(bg, how, "layers", len(doc["layers"]), "markers", len(doc["markers"]), "EventNPC", len(npcs), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:] or [p.name for p in sorted(CACHE.iterdir()) if (p / "scene/markers.json").exists()])
