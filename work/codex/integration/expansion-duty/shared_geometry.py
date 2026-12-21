"""Read-only review of three private dungeons sharing an existing public terrain pack.

Run from the project with python -I -S -B -X utf8 <this file> [--cfc 896].
Only the six reviewed triangle witnesses per pack are decoded. They prove local
surface support, not actor clearance, a spawn, enemy placement, or a clear.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[4]
DATA = ROOT / "data/original-client"
HERE = Path(__file__).resolve().parent
CACHE = ROOT / "work/codex/cache/territories"


class Case(NamedTuple):
    quest: int
    zone: int
    public: int
    bg: str
    tag: str
    layer: int
    faces: tuple[int, ...]  # object, shortcut, exit, range, ring VFX, report NPC
    pair_hash: str          # SHA256 of the two raw digest values in msq-packs


CASES = {
    714: Case(69305, 898, 918, "n4da", "shb", 12, (9657, 4754, 63878, 9080, 9659, 63718),
              "86108c9dfe869e2f6dae00f6db91d96266a1c10d82ed62613542774faacd7c8c"),
    844: Case(70065, 1050, 1056, "m5d4", "ew", 16, (3080, 2974, 55927, 4034, 3080, 55848),
              "f79afb3b062cac8080c675ac5a669c2dc40465fc26c68bd5fc85959fdf7d95d0"),
    896: Case(70210, 1097, 1119, "m5d5", "ew", 15, (53870, 53870, 7190, 53917, 53870, 7425),
              "0eee3eeaf194ab2351d1b7fa7c0214145186314b4bbd8cf656bdd72061a0cd1e"),
}


def check(ok, message):
    if not ok:
        raise ValueError(message)


def one(rows):
    row, = rows
    return row


def read(path, size=None, digest=None):
    check(ROOT in path.parents and path.resolve() == path and path.is_file(), "unexpected input")
    length = path.stat().st_size
    check(0 < length <= 12_000_000 and (size is None or size == length), "file length changed")
    data = path.read_bytes()
    check(digest is None or hashlib.sha256(data).hexdigest() == digest, "cache digest changed")
    return data


def document(path):
    return json.loads(read(path))


def witness(blob, count, index, xyz):
    """RCOL v1, matching CollisionWorld.HeightAt and MaterialPolicy.Default."""
    check(len(blob) >= 48 + count * 48 and 0 <= index < count, "invalid collision length or face")
    sig, ver, total, sources = struct.unpack_from("<4sIII", blob)
    check((sig, ver, total) == (b"RCOL", 1, count), "invalid collision header")
    material, = struct.unpack_from("<Q", blob, 48 + count * 36 + index * 8)
    source, = struct.unpack_from("<I", blob, 48 + count * 44 + index * 4)
    check(source < sources and not material & 0x2000000 and material & 31 != 0x11, "non-standing material")
    values = struct.unpack_from("<9f", blob, 48 + index * 36)
    check(all(math.isfinite(v) for v in (*values, *xyz)), "invalid geometry")
    ax, ay, az, bx, by, bz, cx, cy, cz = values
    x, y, z = xyz
    ux, uy, uz = bx - ax, by - ay, bz - az
    vx, vy, vz = cx - ax, cy - ay, cz - az
    det = ux * vz - uz * vx
    check(det <= -1e-9 and -det >= .7 * math.hypot(uy*vz - uz*vy, det, ux*vy - uy*vx),
          "not an upward floor")
    p = ((x-ax)*vz - (z-az)*vx) / det
    q = (ux*(z-az) - uz*(x-ax)) / det
    h = ay + p*uy + q*vy
    check(min(p, q, 1-p-q) >= -1e-5 and abs(h-y) <= .5, "point outside reviewed floor")
    return dict(face=index, floor=round(h, 4), offset=round(h-y, 4))


def check_pack(case, pack):
    check((pack["territoryId"], pack["bgName"], pack["kind"], pack["cache"]) ==
          (case.public, case.bg, "indoor", "expansion"), "wrong public room")
    fingerprint = hashlib.sha256(bytes.fromhex(pack["markerSha256"] + pack["collisionSha256"])).hexdigest()
    check(fingerprint == case.pair_hash, "reselect witnesses after pack change")
    folder = CACHE / case.bg
    scene = json.loads(read(folder / "scene/markers.json", pack["markerBytes"], pack["markerSha256"]))
    check(scene["territoryTypes"] == [case.zone, case.public] and scene["bg"] == pack["bgPath"],
          "unverified shared background")
    blob = read(folder / "collision/collision.rcol", pack["collisionBytes"], pack["collisionSha256"])
    return scene["markers"], blob


def events(case, gate, duty, npcs, markers):
    def in_zone(v):
        return v["layer"] == "LVD_zone_01" and v["layerSets"] == [case.layer] and v["layerFile"] == "planmap"

    check(npcs["territory"] == case.zone and npcs["bg"] == case.bg, "wrong NPC sheet")
    # 2007457 also occurs in boss rooms. Only compare the zone-layer observation.
    for key, base in (("object", 2000182 if gate["interiorMarker"] else 2007457),
                      ("shortcut", 2000700), ("exit", 2000139)):
        v = one(x for x in markers["eventObjects"] if in_zone(x)
                and x["nativeData"]["ParentData"]["BaseId"] == base)
        row = one(x for x in npcs["eobjs"] if x["instanceId"] == v["InstanceId"])
        check(row["eobjBaseId"] == base and row["layer"] == v["layer"] and row["layerSets"] == v["layerSets"]
              and math.dist(row["position"], v["position"]) <= .02, "mismatched object")
        if base == 2000182:
            check(v["InstanceId"] == gate["interiorMarker"], "wrong entry candidate")
        yield key, v, v["InstanceId"]
    area = one(v for v in markers["eventRanges"] if v["InstanceId"] == duty["flow"]["lgbEventRange"])
    check(in_zone(area) and area["trigger"]["enabled"] is False, "unexpected event range")
    yield "disabledRange", area, area["InstanceId"]
    vfx = one(v for v in markers["vfx"] if v["layer"] in ("sgvf_w_lvd_b0095", "sgvf_w_lvd_b0095_fly")
              and v["layerSets"] == [case.layer])
    yield "ringVfx", vfx, int(vfx["id"].split("/")[-3])


def callbacks(case, gate, duty, quest):
    clear = one(duty["completion"]["clearSequence"])
    after = one(duty["completion"]["postResult"])
    seq = gate["seq"]
    for ev, step, listener, zone, level in (
            (clear, seq, 5010000, case.zone, gate["clearLevel"]),
            (after, seq+1, 5020000, case.public, gate["returnLevel"])):
        check((ev["quest"], ev.get("atSeq", ev.get("completesSeq")), ev["listener"], ev["territory"],
               ev["levelRow"]) == (case.quest, step, listener, zone, level), "wrong callback binding")
    check(clear.get("nextSeq", clear.get("advancesToSeq")) == seq+1, "wrong next sequence")
    report = one(one(s for s in quest["steps"] if s["seq"] == 255 and s["op"] == "complete")["sites"])
    check(report["territory"] == case.public and report["kind"] == "npc", "wrong hand-in room")
    return report


def inspect(cfc):
    case = CASES[cfc]
    gate = one(x for x in document(HERE / "readiness.json")["rows"] if x["cfc"] == cfc)
    duty = document(DATA / f"duties/e27-{case.tag}/cfc-{cfc}.json")
    check((gate["quest"], gate["zone"], gate["returnZone"]) == (case.quest, case.zone, case.public)
          and (duty["cfc"], duty["territoryType"], duty["territoryName"], duty["instanceContent"]) ==
          (cfc, case.zone, case.bg, gate["content"]), "wrong duty linkage")
    page = "5x" if case.tag == "shb" else "6x"
    quest = one(q for q in document(DATA / f"quests/msq-batch/{page}.json")["quests"] if q["id"] == case.quest)
    report = callbacks(case, gate, duty, quest)
    exterior = one(gate["routes"])
    check(exterior["zone"] == one(s for s in quest["steps"] if s["seq"] == gate["seq"]-1)["sites"][0]["territory"],
          "wrong exterior zone")
    entrance = one(x for x in document(DATA / f'npcs/{exterior["zone"]}.json')["eobjs"]
                   if x["instanceId"] == exterior["level"] and x["eobjBaseId"] == exterior["eobj"])
    pack = one(x for x in document(HERE.parent / "terrain-runtime/msq-packs.json")["packs"]
               if x["territoryId"] == case.public)
    markers, blob = check_pack(case, pack)
    npc = one(x for x in markers["eventNpcs"] if x["InstanceId"] == report["instance"])
    check(case.layer not in npc["layerSets"] and npc["layerFile"] == "planevent" and
          npc["nativeData"]["ParentData"]["ParentData"]["BaseId"] == report["actor"]
          and math.dist(npc["position"], report["position"]) <= .02, "wrong return NPC")
    points = list(events(case, gate, duty, document(DATA / f"npcs/{case.zone}.json"), markers))
    points.append(("returnNpc", npc, npc["InstanceId"]))
    checks = {}
    for (key, marker, iid), face in zip(points, case.faces, strict=True):
        check(not marker["effectiveTemporary"] and not marker["effectiveFestivalId"], "temporary marker")
        checks[key] = dict(instance=iid, **witness(blob, pack["triangles"], face, marker["position"]))
    by_key = {k: v["position"] for k, v, _ in points}
    separation = math.dist(by_key["object"], by_key["ringVfx"])
    return dict(cfc=cfc, quest=case.quest, exterior=entrance["instanceId"], zone=case.zone,
                returnZone=case.public, bg=case.bg, surfaces=checks, objectToRing=round(separation, 4),
                arrivalConfirmed=False, arrivalPopRange=None,
                enemyPlacementVerified=False, questAdvanced=False, liveClient=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cfc", type=int, choices=sorted(CASES))
    args = parser.parse_args()
    print(json.dumps([inspect(c) for c in ([args.cfc] if args.cfc else CASES)], indent=2))
