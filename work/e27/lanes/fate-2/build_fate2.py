"""fate-2 lane builder: FATEs of Thanalan (140,141,145,146,147), Coerthas Central Highlands (155), Mor Dhona (156).

Run from the repo root (read-only on everything except the lane folder):
  work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/e27/lanes/fate-2/build_fate2.py

Writes work/e27/lanes/fate-2/stage/data/original-client/e27-fate-2/fates.json (+ register.json).
Join key (MEASURED): Fate.Location (EXH col 9) == InstanceId of an EventRange marker in the territory's
planevent.lgb (SceneBridge cache), layer name FATE_nnn. Monsters: Sapphire legacy layer of the same name.
"""
import gzip
import hashlib
import json
import math
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
AUDIT = "work/world-evidence-pack/v2/FFXIV_TW_7_3_Official_Client_Audit/client_tables/sheets/"
TERR = {140: "w1f1", 141: "w1f2", 145: "w1f3", 146: "w1f4", 147: "w1f5", 155: "r1f1", 156: "l1f1"}
OUT = os.path.join(ROOT, "work/e27/lanes/fate-2/stage/data/original-client/e27-fate-2")

# EXH column index -> community label (validated against the TC candidate CSV header, which has a leading key column)
COL = {0: "Name", 1: "Description", 2: "Objective", 3: "StatusText0", 4: "StatusText1", 5: "StatusText2", 6: "EurekaFate",
       7: "Rule", 8: "FateRuleEx", 9: "Location", 10: "ClassJobLevel", 11: "ClassJobLevelMax", 12: "EventItem",
       13: "TypeToDoValue0", 14: "TypeToDoValue1", 15: "TypeToDoValue2", 16: "IconObjective", 17: "IconMap",
       18: "IconInactiveMap", 19: "Music", 20: "LGBGuardNPCLocation", 21: "ScreenImageAccept", 22: "ScreenImageComplete",
       23: "ScreenImageFailed", 25: "RequiredQuest", 26: "SpecialFate", 28: "GivenStatus", 30: "AdventEvent",
       31: "MoonFaireEvent", 33: "FATEChain", 36: "ArrayIndex", 38: "ReqEventItem", 39: "TurnInEventItem"}


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def sheet(name):
    rows = {}
    for line in gzip.open(os.path.join(ROOT, AUDIT, name), "rt", encoding="utf8"):
        r = json.loads(line)
        rows[r["row_id"]] = r["values"]
    return rows


def desc(v):
    """Sheet strings are either str or {raw_base64, preview_utf8}; SeString 02 10 01 03 = line break."""
    t = v["preview_utf8"] if isinstance(v, dict) else v
    return t.replace("\x02\x10\x01\x03", "\n")


def rnd(x, n=3):
    return round(float(x), n)


def main():
    fate = sheet("fate_tc.jsonl.gz")
    bnpc = sheet("bnpcname_tc.jsonl.gz")
    evitem = sheet("eventitem_tc.jsonl.gz")
    loc2fate = {}
    for fid, v in fate.items():
        if v[9]:
            loc2fate.setdefault(v[9], []).append(fid)
    entries, unresolved_ranges = [], []
    src_hash = {}
    for tid, bg in TERR.items():
        pe = os.path.join(ROOT, "state/conversion-cache/territories/%s/scene/layers/planevent.json" % bg)
        src_hash[bg] = sha(pe)
        lay = json.load(open(pe, encoding="utf8"))
        sp = json.load(open(os.path.join(ROOT, "data/original-client/spawns/%d.json" % tid), encoding="utf8"))
        place = sp["territory"]["placeName"]
        legacy = {}
        for g in sp["separate"]["legacyFate"]:
            legacy.setdefault(g["layer"], []).append(g)
        mappy = {}
        for o in sp["separate"]["observedFateRows"]:
            mappy.setdefault(o["fateId"], []).append(o)
        by_layer = {}
        for m in lay["markers"]:
            by_layer.setdefault(m.get("layerId"), []).append(m)
        for m in lay["markers"]:
            if m["type"] != "EventRange" or m["InstanceId"] not in loc2fate:
                continue
            for fid in loc2fate[m["InstanceId"]]:
                v = fate[fid]
                cols = {COL[i]: v[i] for i in COL}
                sc = m["transform"]["scale"]
                same_layer = by_layer[m["layerId"]]
                fr = [x for x in same_layer if x["type"] == "FateRange"]
                lname = m["layer"]
                mons = []
                for g in legacy.get(lname, []):
                    bid = g["bnpcName"]["id"]["value"]
                    pts = []
                    for p in g["points"]:
                        d = math.hypot(p["position"][0] - m["position"][0], p["position"][2] - m["position"][2])
                        pts.append({"position": [rnd(c, 2) for c in p["position"]], "level": p["level"], "legacyInstanceId": p["instanceId"],
                                    "distanceToRangeCentreM": rnd(d, 1)})
                    mons.append({"bnpcNameId": bid, "tcName": bnpc[bid][0], "bnpcBase": g["bnpcBase"]["value"],
                                 "levelRange": g["levelRange"], "count": g["count"], "points": pts,
                                 "evidence": "INFERRED binding: Sapphire legacy layer %s (tier legacy_layout_candidate) == client planevent layer name; name from BNpcName TC row %d (MEASURED)" % (lname, bid)})
                mp = []
                for o in mappy.get(fid, []):
                    mp.append({"bnpcNameId": o["bnpcNameId"], "bnpcBase": o["bnpcBase"], "tcName": o["tcName"], "rows": o["rows"]})
                mon_ids = {x["bnpcNameId"] for x in mons}
                mp_ids = {x["bnpcNameId"] for x in mp}
                if not mons and not mp:
                    mstat = "no-monster-evidence"
                elif mon_ids == mp_ids:
                    mstat = "legacy-layer == mappy"
                elif mon_ids and mp_ids and (mon_ids & mp_ids):
                    mstat = "partial-overlap"
                elif mon_ids and not mp_ids:
                    mstat = "legacy-layer-only"
                elif mp_ids and not mon_ids:
                    mstat = "mappy-only"
                else:
                    mstat = "conflict"
                radius = sc[0] / 2
                for x in mons:
                    x["corroboratedByMappy"] = x["bnpcNameId"] in mp_ids
                    x["pointsWithinTwiceRadius"] = sum(1 for q in x["points"] if q["distanceToRangeCentreM"] <= 2 * radius)
                near = [x for x in mons if x["pointsWithinTwiceRadius"] == len(x["points"])]
                if any(x["corroboratedByMappy"] for x in near):
                    grade, why = "A", "legacy-layer monster also observed for this Fate id (Mappy) and all its points lie within 2x range radius"
                elif near and not mp_ids:
                    grade, why = "B", "legacy-layer monsters only (INFERRED), all points within 2x range radius, no observation to cross-check"
                elif not mons and mp_ids:
                    grade, why = "M", "observed monster names only (no placement); positions OPEN"
                else:
                    grade, why = "C", "no usable binding: %s" % mstat
                items = {}
                for k in ("EventItem", "ReqEventItem", "TurnInEventItem"):
                    iid = cols[k]
                    if iid:
                        items[k] = {"id": iid, "tcName": evitem.get(iid, [None])[0]}
                entries.append({
                    "fateId": fid, "name": cols["Name"], "description": desc(cols["Description"]), "objectiveText": cols["Objective"],
                    "statusText": [cols["StatusText0"], cols["StatusText1"], cols["StatusText2"]],
                    "territory": {"territoryType": tid, "bg": bg, "placeName": place},
                    "level": {"min": cols["ClassJobLevel"], "max": cols["ClassJobLevelMax"]},
                    "rule": {"ruleCol7": cols["Rule"], "fateRuleEx": cols["FateRuleEx"], "typeToDoValue": [cols["TypeToDoValue0"], cols["TypeToDoValue1"], cols["TypeToDoValue2"]],
                             "meaning": "OPEN (community labels only; value semantics not verified for TC 7.3)"},
                    "eventItems": items,
                    "seasonalFlags": {"adventEvent": cols["AdventEvent"], "moonFaireEvent": cols["MoonFaireEvent"]},
                    "requiredQuest": cols["RequiredQuest"], "fateChain": cols["FATEChain"], "specialFate": cols["SpecialFate"],
                    "position": {
                        "centre": [rnd(c, 2) for c in m["position"]], "scale": [rnd(c, 2) for c in sc],
                        "shape": m["trigger"]["shape"], "yaw": rnd(m["transform"]["rotation"][1], 4) if m["transform"]["rotation"] else 0,
                        "radiusM": rnd(sc[0] / 2, 2),
                        "radiusEvidence": "INFERRED: radius = scale.x/2 for TriggerBoxShapeCylinder (scale 1 = 1 m diameter assumed, not verified in the client)" if m["trigger"]["shape"].endswith("Cylinder") else "OPEN: non-cylinder shape; use scale as a box",
                        "evidence": "MEASURED: Fate.Location %d == EventRange InstanceId in %s planevent layer %s (layerId %d); EventRange Enabled=%s"
                                    % (m["InstanceId"], bg, lname, m["layerId"], m["nativeData"]["ParentData"].get("Enabled")),
                        "fateRangeMarkersInLayer": [{"instanceId": x["InstanceId"], "centre": [rnd(c, 2) for c in x["position"]], "scale": [rnd(c, 2) for c in x["transform"]["scale"]],
                                                    "fateLayoutLabelId": x["nativeData"].get("FateLayoutLabelId")} for x in fr],
                        "layer": lname, "layerId": m["layerId"], "rangeInstanceId": m["InstanceId"]},
                    "monsters": mons, "monstersObservedMappy": mp, "monsterEvidenceStatus": mstat, "monsterBinding": {"grade": grade, "reason": why},
                    "rewards": {"exp": "OPEN", "gil": "OPEN", "items": "OPEN", "note": "no ARR-level FATE EXP/gil source in local data; ParamGrow has no FATE column; the 400-cell EXP matrix covers levels 80-99 only (Global Dawntrail tests)"},
                    "objectives": {"kind": "OPEN", "goalCount": "OPEN", "durationSec": "OPEN", "bossBnpcName": "OPEN"},
                    "excluded": "empty TC Name in Fate sheet; never invent a name" if not cols["Name"] else None,
                    "open": False,
                })
    # ranges of FATE_nnn layers in these territories not bound to any Fate row
    bound = {(e["territory"]["bg"], e["position"]["rangeInstanceId"]) for e in entries}
    for tid, bg in TERR.items():
        lay = json.load(open(os.path.join(ROOT, "state/conversion-cache/territories/%s/scene/layers/planevent.json" % bg), encoding="utf8"))
        for m in lay["markers"]:
            if m["type"] == "EventRange" and str(m.get("layer", "")).startswith("FATE_") and (bg, m["InstanceId"]) not in bound:
                unresolved_ranges.append({"bg": bg, "layer": m["layer"], "instanceId": m["InstanceId"]})
    entries.sort(key=lambda e: (e["territory"]["territoryType"], e["fateId"]))
    share = {}
    for e in entries:
        share.setdefault(e["position"]["rangeInstanceId"], []).append(e["fateId"])
    for e in entries:
        e["sharedRangeWithFateIds"] = [x for x in share[e["position"]["rangeInstanceId"]] if x != e["fateId"]]
    # Fate rows observed by Mappy in these territories that did not resolve through Location
    obs_unbound = []
    got = {e["fateId"] for e in entries}
    for tid in TERR:
        sp = json.load(open(os.path.join(ROOT, "data/original-client/spawns/%d.json" % tid), encoding="utf8"))
        for fid in sorted({o["fateId"] for o in sp["separate"]["observedFateRows"]}):
            if fid not in got:
                obs_unbound.append({"territoryType": tid, "fateId": fid, "name": fate[fid][0]})
    for e in entries:
        pass
    doc = {
        "schema": "e27-fate-2/fates/1",
        "scope": "FATE rows whose Fate.Location resolves to an EventRange in planevent.lgb of territories 140,141,145,146,147,155,156",
        "sources": {
            "fateSheet": {"path": AUDIT + "fate_tc.jsonl.gz", "sha256": sha(os.path.join(ROOT, AUDIT, "fate_tc.jsonl.gz")), "tier": "client_sheet (audit export of installed exd/fate_0_tc.exd)"},
            "bnpcName": {"path": AUDIT + "bnpcname_tc.jsonl.gz", "sha256": sha(os.path.join(ROOT, AUDIT, "bnpcname_tc.jsonl.gz")), "tier": "client_sheet"},
            "planevent": {"files": {bg: {"path": "state/conversion-cache/territories/%s/scene/layers/planevent.json" % bg, "sha256": h} for bg, h in src_hash.items()}, "tier": "client_layout (SceneBridge parse of installed planevent.lgb)"},
            "legacyMonsters": {"path": "data/original-client/spawns/<territory>.json separate.legacyFate", "tier": "legacy_layout_candidate (Sapphire 620aed1, README targets 3.3)"},
            "mappy": {"path": "data/original-client/spawns/<territory>.json separate.observedFateRows", "tier": "observation (community, no version)"}},
        "counts": {"entries": len(entries), "byTerritory": {str(t): sum(1 for e in entries if e["territory"]["territoryType"] == t) for t in TERR},
                   "monsterEvidenceStatus": {s: sum(1 for e in entries if e["monsterEvidenceStatus"] == s) for s in sorted({e["monsterEvidenceStatus"] for e in entries})},
                   "entriesSharingARangeWithAnother": sum(1 for e in entries if e["sharedRangeWithFateIds"]), "seasonalFlagged": sum(1 for e in entries if e["seasonalFlags"]["adventEvent"] or e["seasonalFlags"]["moonFaireEvent"]), "withEmptyName": sum(1 for e in entries if not e["name"]),
                   "bindingGrade": {g: sum(1 for e in entries if e["monsterBinding"]["grade"] == g) for g in "ABMC"},
                   "fateLayerRangesNotBoundToAnyFateRow": len(unresolved_ranges), "mappyFatesNotBoundByLocation": len(obs_unbound)},
        "fateLayerRangesNotBoundToAnyFateRow": unresolved_ranges, "mappyFatesNotBoundByLocation": obs_unbound,
        "fates": entries}
    os.makedirs(OUT, exist_ok=True)
    json.dump(doc, open(os.path.join(OUT, "fates.json"), "w", encoding="utf8", newline="\n"), ensure_ascii=False, indent=1)
    open(os.path.join(OUT, "fates.json"), "a", encoding="utf8", newline="\n").write("\n")
    reg = {"schema": "e27-fate-2/register/1", "enabled": False, "switch": "OF_E27_FATE2", "data": "data/original-client/e27-fate-2/fates.json",
           "openFates": [], "note": "every entry is closed: goal/duration/rewards/packets are OPEN. Overlaps with lane c5-sys-fates (data/original-client/e27-sys-fates/fates-2x.json): same Fate ids; this lane adds LGB range + layer-bound monsters."}
    json.dump(reg, open(os.path.join(OUT, "register.json"), "w", encoding="utf8", newline="\n"), ensure_ascii=False, indent=1)
    open(os.path.join(OUT, "register.json"), "a", encoding="utf8", newline="\n").write("\n")
    print(json.dumps(doc["counts"], ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
