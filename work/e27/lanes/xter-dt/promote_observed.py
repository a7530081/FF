"""Switch for the Dawntrail field spawn files (data/original-client/spawns/<1187..1192>.json).

The files ship with ambient = [] (so nothing is spawned from observations by default) and observedAnchors[] (the same group/point shape
FieldTerritory.ReadDatasetSpawns reads). This script copies observedAnchors into ambient, keeping the tier labels, so a served field map spawns them.
  python -I -B -X utf8 tools/e27/xter_dt/promote_observed.py [--repo ROOT] [--min-pair-rows N] [--undo] [territoryId ...]
--min-pair-rows N  only groups with at least N Mappy rows of the (BNpcName, BNpcBase) pair are promoted (default 10; a pair seen only a few times is more
                   likely a quest/duty actor than a field monster; implementation_choice).
--undo             sets ambient back to [] (observedAnchors stays).
Known wart (code, not data): ReadDatasetSpawns labels every placement text "legacy_layout_candidate"; these are observation_cluster. Counts in the file are updated.
"""
import argparse, json, sys
from pathlib import Path

FIELDS = [1187, 1188, 1189, 1190, 1191, 1192]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=str(Path(__file__).resolve().parents[3]))
    ap.add_argument("--min-pair-rows", type=int, default=10)
    ap.add_argument("--undo", action="store_true")
    ap.add_argument("ids", nargs="*", type=int)
    a = ap.parse_args()
    for t in a.ids or FIELDS:
        p = Path(a.repo) / f"data/original-client/spawns/{t}.json"
        doc = json.loads(p.read_text("utf-8"))
        if a.undo:
            doc["ambient"] = []
        else:
            doc["ambient"] = [g for g in doc["observedAnchors"] if g["observedInMappy"]["rows"] >= a.min_pair_rows]
        doc["counts"]["ambientGroups"] = len(doc["ambient"])
        doc["counts"]["ambientPoints"] = sum(len(g["points"]) for g in doc["ambient"])
        p.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")
        print(t, "ambient groups", doc["counts"]["ambientGroups"], "points", doc["counts"]["ambientPoints"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
