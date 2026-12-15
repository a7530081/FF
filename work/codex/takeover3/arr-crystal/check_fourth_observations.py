"""Optional, local-only check for the three unbound 3566 placements. No downloads."""
import gzip
import json
from math import dist
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OBS = ROOT / "work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/battle_npc_observations.jsonl.gz"
DATA = ROOT / "data/original-client"


def check():
    layout = json.loads((DATA / "spawns/156.json").read_bytes())
    source = json.loads((DATA / "quests/e27-gap-data-3/65589.json").read_bytes())
    levels = {p["levelRowId"]: p for p in layout["separate"]["levelSheet"]}
    expected = {5045957, 5046029, 5046030}
    pending = {}
    for row in next(s for s in source["steps"] if s["seq"] == 4)["e27EnemyRows"]:
        if row["object"] != 3566:
            continue
        observation, = row["observationsWithinRadius"]
        pending[observation["line"]] = (row["levelRow"], observation["id"])
    if len(pending) != 3 or {p[0] for p in pending.values()} != expected:
        raise ValueError("missing or duplicated observations")
    with gzip.open(OBS, "rb") as stream:
        for line, raw in enumerate(stream, 1):
            if line not in pending:
                continue
            site, record = pending.pop(line)
            point = levels[site]
            o = json.loads(raw)
            delta = dist(point["position"], [o[k] for k in "xyz"])
            if not (o["id"] == record and o["zone_id"] == layout["territory"]["territoryType"] == 156
                    and point["bnpcBase"]["value"] == int(o["base_id"]) == 3566 and o["nid"] == 3179
                    and o["_TW_7_3_verified"] is False and delta <= point["radius"]):
                raise ValueError(f"observation mismatch at {site}")
            print(f"Level {site}, line {line}, distance {delta:.3f}m, 3179 candidate only")
            if not pending:
                return
    raise ValueError("incomplete local observation file")


if __name__ == "__main__":
    check()
