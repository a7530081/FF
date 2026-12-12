"""E27 lane xter-hw: merge the Heavensward rows into COPIES (or, with --write, the live files) of the four travel data files.

Usage: python -I -B -X utf8 tools/original-client/e27_xter_hw/merge_travel_data.py [repo root] [--out <dir>] [--write]
  default   dry run: prints what would be added.
  --out D   writes merged copies under D (data/original-client/travel/{aetherytes,zone-lines,territories}.json and data/territories/travel-index.json).
  --write   rewrites the live files in place (integrator only).
Adds only rows whose key is absent (aetheryteId / exitInstanceId / territory / telepo id), keeps every existing row byte-for-byte as data, updates the counts.
Consumers: TravelCatalog.Load (src/Reimagined.Runs/ClientTravel.cs) reads the first three; TravelBook.Load (TerritoryTravel.cs) reads travel-index.json;
work/original-client-run/travel_flow.py reads territories.json. Idempotent.
"""
import json, sys
from pathlib import Path

args = sys.argv[1:]
root = Path(args[0]) if args and not args[0].startswith("--") else Path(__file__).resolve().parents[3]
out_dir = Path(args[args.index("--out") + 1]) if "--out" in args else None
write = "--write" in args
B = root / "data/original-client/e27-xter-hw"
T = root / "data/original-client/travel"


def jl(p):
    return json.loads(Path(p).read_text("utf-8"))


def put(rel, doc):
    dst = (root if write else out_dir) / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("  wrote", dst)


aet_doc = jl(T / "aetherytes.json"); aet_new = jl(B / "aethernet.json"); sup = jl(B / "travel-index-supplement.json")
zl_doc = jl(T / "zone-lines.json"); zl_new = jl(B / "zone-lines.json")
tr_doc = jl(T / "territories.json"); tr_new = jl(B / "travel-territories.json")
bk_doc = jl(root / "data/territories/travel-index.json"); bk = sup["travelBook"]

have = {a["aetheryteId"] for a in aet_doc["aetherytes"]}
add_a = [a for a in aet_new["aetherytes"] if a["aetheryteId"] not in have]
add_in = {k: v for k, v in sup["telepo"].items() if k not in aet_doc["teleportCost"]["inputsPerTerritory"]}
have_z = {z["exitInstanceId"] for z in zl_doc["zoneLines"]}
add_z = [z for z in zl_new["zoneLines"] if z["exitInstanceId"] not in have_z]
have_t = {t["territory"] for t in tr_doc["territories"]}
add_t = [t for t in tr_new["territories"] if t["territory"] not in have_t]
have_b = {a["aetheryteId"] for a in bk_doc["aetherytes"]}
add_b = [a for a in bk["aetherytes"] if a["aetheryteId"] not in have_b]
add_bt = {k: v for k, v in bk["telepo"].items() if k not in bk_doc["telepo"]}
print("travel/aetherytes.json rows to add:", [a["aetheryteId"] for a in add_a], "+ teleportCost inputs", sorted(add_in, key=int))
print("travel/zone-lines.json lines to add:", len(add_z), "| travel/territories.json rows to add:", [t["territory"] for t in add_t])
print("travel-index.json aetherytes to add:", [a["aetheryteId"] for a in add_b], "telepo:", sorted(add_bt, key=int))
if not (write or out_dir):
    sys.exit(0)
aet_doc["aetherytes"] += add_a
aet_doc["teleportCost"]["inputsPerTerritory"].update(add_in)
c = aet_doc["counts"]
c["rows"] = len(aet_doc["aetherytes"]); c["teleportListed"] = sum(a["teleportListed"] for a in aet_doc["aetherytes"])
c["aethernetShards"] = sum(a["kind"] != "aetheryte" for a in aet_doc["aetherytes"])
zl_doc["zoneLines"] += add_z
zl_doc["counts"]["zoneLines"] = len(zl_doc["zoneLines"]); zl_doc["counts"]["backgrounds"] = len({z["bg"] for z in zl_doc["zoneLines"]})
zl_doc["counts"]["withDestination"] = sum(1 for z in zl_doc["zoneLines"] if z["destPosition"])
tr_doc["territories"] += add_t
tr_doc["counts"]["territories"] = len(tr_doc["territories"]); tr_doc["counts"]["mountAllowed"] = sum(t["mountAllowed"] for t in tr_doc["territories"])
bk_doc["aetherytes"] += add_b
bk_doc["telepo"] = {**bk_doc["telepo"], **add_bt}
put("data/original-client/travel/aetherytes.json", aet_doc); put("data/original-client/travel/zone-lines.json", zl_doc)
put("data/original-client/travel/territories.json", tr_doc); put("data/territories/travel-index.json", bk_doc)
