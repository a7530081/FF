"""Stream the AkuTrack observation catalogue (read-only, untrusted data) and keep only rows of the duty maps.
Run: python -I -B work/lane-duty/tools/extract_aku.py  (about 1-3 minutes). Output: work/lane-duty/build/aku_duty_rows.json
Join key is the TC Map id / zone id of the duty (by_map_and_zone.csv): zone ids = territory ids; map ids 31,8,34,40,35 and 1067's map."""
import gzip, json, sys
from pathlib import Path
SRC = Path("D:/Download/remake/work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/all_game_object_observations.jsonl.gz")
OUT = Path("D:/Download/remake/work/lane-duty/build/aku_duty_rows.json")
ZONES = {1036, 1037, 1038, 1045, 1067, 1016, 592}
keep = []
with gzip.open(SRC, "rt", encoding="utf8") as f:
    for l in f:
        r = json.loads(l)
        if r.get('zone_id') not in ZONES:
            continue
        keep.append({k2: r.get(k2) for k2 in ("id", "objecttype", "zone_id", "map_id", "base_id", "moid", "nid", "npiid", "hit_radius", "x", "y", "z", "rotation", "extra", "_source_class", "uuid")})
OUT.write_text(json.dumps(keep, ensure_ascii=False), encoding="utf8")
print(len(keep))
