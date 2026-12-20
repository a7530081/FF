"""Check the expansion crystal rows against approved terrain data. Read-only."""
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
TRAVEL = ROOT / "data/original-client/travel"
TERRAIN = ROOT / "work/codex/integration/terrain-runtime"
CACHE = ROOT / "work/codex/cache/territories"
EXISTING = ROOT / "state/conversion-cache/territories"
HW_BASE = {
    "r2t1": "bb2f455db2dbd56e34f005df5f89d5d7642fa4ca73d6736b44c60e533f1f7783",
    "r2t2": "00b70fc6946e23a55101dd0643960518f54ddd0d35b963e3fe2d0a7bd10307a5",
    "r2f1": "624d96c932ecbf3b6036ab89ca271a4083653972a04f19141ea9cee82550a7be",
    "a2f1": "221efcd1b8f88c8bd85e9c0091dcf10439bf5c46b143e583415626cafe809a93",
}


def read(path):
    return json.loads(path.read_bytes())


def identity(row):
    return [row[k] for k in ("name", "kind", "territory", "teleportListed", "aethernetGroup",
                             "requiredQuest", "invisible", "territoryTelepo")]


def markers(pack):
    folder = EXISTING if pack.get("cache") == "existing" else CACHE
    path = folder / pack["bgName"] / "scene/markers.json"
    assert path.resolve(strict=True) == path and path.is_relative_to(folder)
    assert 0 < path.stat().st_size <= 32 << 20
    if "markerBytes" in pack:
        assert path.stat().st_size == pack["markerBytes"]
    raw = path.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == pack["markerSha256"]
    doc = json.loads(raw)
    assert pack["territoryId"] in doc["territoryTypes"] and pack["bgPath"] == doc["bg"]
    return doc["markers"]


def match(data, key, expected, instance):
    row, = (r for r in data[key] if r["InstanceId"] == instance)
    assert not row["effectiveTemporary"] and row["effectiveFestivalId"] == 0
    assert math.dist(row["position"], expected["position"]) < .002
    return row


def validate():
    base = {r["aetheryteId"]: r for r in read(TRAVEL / "aetherytes.json")["aetherytes"]}
    packs = {}
    for name in ("packs", "msq-packs"):
        for row in read(TERRAIN / (name + ".json"))["packs"]:
            if row["kind"] in ("town", "field"):
                assert row["territoryId"] not in packs
                packs[row["territoryId"]] = row

    base_maps = read(ROOT / "data/territories/served-index.json")["territories"]
    for bg, digest in HW_BASE.items():
        meta = base_maps[bg]
        assert meta["served"] in ("town", "field") and meta["territoryId"] not in packs
        packs[meta["territoryId"]] = dict(territoryId=meta["territoryId"], bgName=bg,
            markerSha256=digest, bgPath="bg/" + meta["bgPath"], cache="existing")
    rows, origin = {}, {}
    repeats = 0
    for suffix in ("sb", "shb", "ew", "dt"):
        for row in read(TRAVEL / f"aetherytes-{suffix}.json")["aetherytes"]:
            i = row["aetheryteId"]
            if i in rows:
                prior = rows[i]
                assert identity(prior) == identity(row) and prior["crystal"] == row["crystal"]
                for k in ("levelId", "position", "facing", "bg"):
                    assert prior["arrival"][k] == row["arrival"][k]
                repeats += 1
            else:
                rows[i], origin[i] = row, suffix
    assert len(rows) == 146 and repeats == 38 and set(base) & rows.keys() == set(range(62, 69))
    prices = read(TRAVEL.parent / "e27-xter-hw/travel-index-supplement.json")["telepo"]
    for row in read(TRAVEL.parent / "e27-blk-npcs-hw/aetherytes.json")["aetherytes"]:
        i = row["aetheryteId"]
        assert i not in base and prices[str(row["territory"])] == row["territoryTelepo"]
        if i in rows:
            assert i in (91, 92) and row["invisible"] and identity(row) == identity(rows[i])
            repeats += 1
            continue
        rows[i], origin[i] = row, "hw"
    assert len(rows) == 165 and repeats == 40
    for i in set(base) & rows.keys():
        assert identity(base[i]) == identity(rows[i]) and base[i]["arrival"] is None
        del rows[i]
    hidden = {i for i, r in rows.items() if r["invisible"]}
    required = {i for i, r in rows.items() if r["requiredQuest"] is not None}
    assert len(hidden) == 17 and len(required) == 10 and required <= hidden
    assert hidden == {i for i, r in rows.items() if not r["crystal"]}

    by_zone = defaultdict(list)
    for i, row in rows.items():
        if i not in hidden:
            by_zone[row["territory"]].append((i, row))
    references = []
    for zone, sites in sorted(by_zone.items()):
        pack = packs[zone]
        data = markers(pack)
        for i, row in sites:
            spot, = row["crystal"]
            pop = row["levels"][3] if i == 204 else row["arrival"]
            assert row["arrival"] == row["levels"][0] and pop["gap"] is None
            if i == 204:
                assert zone == 1188 and pop["levelId"] == 10566195
            assert pop["bg"] == spot["bg"] == pack["bgName"]
            c = match(data, "aetherytes", spot, spot["instanceId"])
            assert c["type"] == "Aetheryte" and c["nativeData"]["ParentData"]["BaseId"] == i
            p = match(data, "popRanges", pop, pop["levelId"])
            assert p["type"] == "PopRange"
            matrix = p["matrix"]
            yaw = math.atan2(matrix[8], matrix[10])
            assert abs(math.remainder(yaw - pop["facing"], math.tau)) <= .0001
            assert math.dist(matrix[12:15], pop["position"]) <= .002
            fee = row["territoryTelepo"]
            references.append(dict(id=i, zone=zone, bg=pack["bgName"], pop=p["InstanceId"],
                approved="pops" not in pack or p["InstanceId"] in pack["pops"], pos=matrix[12:15], yaw=yaw,
                marker=c["InstanceId"], xyz=c["position"], group=row["aethernetGroup"],
                listed=row["teleportListed"], x=fee["x"], y=fee["y"]))
    assert len(references) == 141
    assert all(r["approved"] for r in references)
    assert Counter(origin[r["id"]] for r in references if r["approved"]) == dict(hw=19, sb=29, shb=28, ew=32, dt=33)
    assert sum(r["listed"] and r["approved"] for r in references) == 80
    return references


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    result = validate()
    if sys.argv[1:] == ["--rows"]:
        print(json.dumps(result, separators=(",", ":"), allow_nan=False))
    else:
        print("205 rows, 40 repeats, 7 existing IDs, 17 hidden, 141 eligible (80 main, 61 shards)")
