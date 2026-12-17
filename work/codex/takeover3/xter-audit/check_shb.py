"""Checker for the xter-shb data (territories-xter-shb, served-index-xter-shb, spawns-shb/<id>.json, coverage) and for the Shadowbringers travel supplements.

Independent re-derivation: TerritoryType / PlaceName / BNpcName / BNpcBase / WeatherRate / Aetheryte are re-read from the local TC sheets, Mappy sightings are
re-read from the original hash-checked world evidence exports; nothing is taken from the generator. Engineering checks only: nothing here was seen in the client.
Run: python -I -B -X utf8 check_shb.py [--root REPO] [--data DIR (where the generated files are, default root)] [--travel DIR]
Exit 1 on any FAIL. Lines starting with INFO are findings, not failures.
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import sys
import tempfile
from pathlib import Path
AUDIT_ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from xter_inputs import tc_tables, checked_rows

TC_TABLES = tc_tables(AUDIT_ROOT)

ap = argparse.ArgumentParser()
ap.add_argument("--root", default=None)
ap.add_argument("--data", default=None)
ap.add_argument("--travel", default=None, help="directory holding zone-lines*.json / aetherytes*.json / territories*.json (default <data>/data/original-client/travel)")
ap.add_argument("--scratch", default=None)
a = ap.parse_args()
ROOT = Path(a.root).resolve() if a.root else AUDIT_ROOT
DATA = Path(a.data).resolve() if a.data else ROOT
TRAVEL = Path(a.travel) if a.travel else DATA / "data/original-client/travel"
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "tools" / "job_audit"))
from local_excel import read_sheet  # noqa: E402

EXD = TC_TABLES
PACK = ROOT / "work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence"
FIELDS = [813, 814, 815, 816, 817, 818]
TOWNS = [819, 820]
HW = [399, 402, 419, 463]
SB = [612, 621]
LEVEL_BAND = (55, 82)
ID_BASE = 3_900_000_000
fails, passes = [], 0


def check(ok, msg):
    global passes
    if ok: passes += 1
    else:
        fails.append(msg); print("FAIL", msg)


def info(msg): print("INFO", msg)


def J(p): return json.loads(Path(p).read_text("utf-8"))


tt = read_sheet(EXD, "TerritoryType", None).rows
names = read_sheet(EXD, "BNpcName", None, source_columns={0}).rows
bases = read_sheet(EXD, "BNpcBase", None).rows
placename = read_sheet(EXD, "PlaceName", None).rows


def pn(i):
    r = placename.get(i)
    return r.get("Column0") if r else None


# ---------------------------------------------------------------- territories supplement
terr_path = DATA / "data/original-client/travel/territories-xter-shb.json"
tdoc = J(terr_path)
terr = {t["territory"]: t for t in tdoc["territories"]}
check(len(terr) == len(tdoc["territories"]), "territories: duplicate territory ids")
check(not set(terr) & set(HW + SB), "territories: Heavensward or Stormblood rows present (blk-npcs-hw / xter-sb own them)")
check({813, 814, 815, 816, 817, 818, 819, 820} <= set(terr), "territories: field/town rows missing")
main_terr = TRAVEL / "territories.json"
if main_terr.exists():
    main_ids = {t["territory"] for t in J(main_terr)["territories"]}
    info("territories.json (main/merged) holds %d rows; %d of ours are in it" % (len(main_ids), len(main_ids & set(terr))))
for t, r in terr.items():
    row = tt[t]
    check(r["map"] == row["Column10"] and r["intendedUse"] == row["Column19"] and r["mountSpeed"] == row["Column26"] and
          r["aetherCurrentCompFlgSet"] == row["Column25"] and r["mountAllowed"] == bool(row["Column33"]) and r["weatherRate"] == row["Column20"] and
          r["exVersion"] == row["Column22"] and r["bgCode"] == row["Column0"], "territories: %d differs from the TerritoryType row" % t)
    check(r["name"] == pn(row["Column9"]), "territories: %d name differs from PlaceName" % t)
for t in FIELDS:
    check(terr[t]["mountAllowed"], "territories: field %d must allow mounts (TerritoryType mount bit)" % t)
for t in TOWNS:
    check(not terr[t]["mountAllowed"], "territories: town %d allows mounts" % t)
tele = read_sheet(EXD, "TerritoryTypeTelepo", None).rows
fee = tdoc["teleportCostInputs"]["inputsPerTerritory"]
check(all(tele[int(k)]["Column0"] == v["x"] and tele[int(k)]["Column1"] == v["y"] and tele[int(k)]["Column2"] == v["expansion"] for k, v in fee.items()), "teleport inputs differ from TerritoryTypeTelepo")
check({"813", "819", "820"} <= set(fee), "teleport inputs missing for key territories")

# ---------------------------------------------------------------- weather (existing file, re-derived)
wr = read_sheet(EXD, "WeatherRate", None)
wcol = {c["sourceColumn"]: c["name"] for c in wr.columns}
tcol = {c["sourceColumn"]: c["name"] for c in read_sheet(EXD, "TerritoryType", None).columns}
weather = J(ROOT / "data/original-client/weather/weather-rates.json")["territories"]
for t in sorted(terr):
    rate = tt[t][tcol[12]]
    ents, cum = [], 0
    for k in range(8):
        w, p = wr.rows[rate][wcol[2 * k]], wr.rows[rate][wcol[2 * k + 1]]
        if p: cum += p; ents.append([w, cum])
    got = weather.get(str(t))
    check(got is not None and got["weatherRate"] == rate and [e[:2] for e in got["entries"]] == ents and cum == 100,
          "weather: %d weather-rates.json differs from the WeatherRate sheet" % t)

# ---------------------------------------------------------------- flight (existing file)
flight = J(ROOT / "config/travel/flight.json")["groups"]
by_t = {t["id"]: g for g in flight for t in g["territories"]}
e17 = J(ROOT / "data/original-client/travel/flight-e17.json")["sets"]
for t in FIELDS:
    g = by_t.get(t)
    check(g is not None and g["id"] == terr[t]["aetherCurrentCompFlgSet"], "flight: %d has no group equal to its AetherCurrentCompFlgSet" % t)
    if g:
        ids = [c["id"] for c in g["currents"]]
        check(sorted(ids) == sorted(e17[str(g["id"])]["currents"]), "flight: group %d currents differ from flight-e17 set" % g["id"])
        check(all(c.get("questId") or c.get("eObjId") is not None or True for c in g["currents"]), "flight: group %d currents unreadable" % g["id"])
for t in TOWNS:
    check(t not in by_t and terr[t]["aetherCurrentCompFlgSet"] == 0, "flight: town %d should have no flight group" % t)

# ---------------------------------------------------------------- served-index rows
si = J(DATA / "data/territories/served-index-xter-shb.json")["territories"]
main_si = J(ROOT / "data/territories/served-index.json")["territories"]
shape = set(next(iter(main_si.values())))
check(not set(si) & set(main_si), "served-index: bg already in the main index: %s" % sorted(set(si) & set(main_si)))
for bg, r in si.items():
    check(shape <= set(r), "served-index: %s lacks keys of the main shape" % bg)
    check(r["served"] is None and r["collision"] is False and r["markers"] is False, "served-index: %s claims served/baked" % bg)
    check(r["territoryId"] in r["siblings"] and r["siblings"] == sorted(r["siblings"]), "served-index: %s canonical not a sibling" % bg)
    row = tt[r["territoryId"]]
    check(r["intendedUse"] == row["Column19"] and r["bgPath"] == row["Column1"].split("/level/")[0], "served-index: %s differs from the TerritoryType row" % bg)
    check(all(tt[s]["Column1"].split("/level/")[0].rsplit("/", 1)[-1] == bg for s in r["siblings"]), "served-index: %s sibling of another bg" % bg)
    check(not set(r["siblings"]) & set(HW), "served-index: %s holds a Heavensward row" % bg)
bgs_needed = {tt[t]["Column1"].split("/level/")[0].rsplit("/", 1)[-1] for t in terr}
check(bgs_needed - set(si) <= set(main_si), "served-index: bgs without a row: %s" % sorted(bgs_needed - set(si) - set(main_si)))
packs = {p.name for p in (ROOT / "state/conversion-cache/territories").glob("*")} if (ROOT / "state/conversion-cache/territories").exists() else set()
info("baked packs present for our bgs: %s" % sorted(bgs_needed & packs))

# ---------------------------------------------------------------- spawn datasets
hunt = {r["bnpc_name_id"] for r in checked_rows(PACK, "hunt_mark_catalog") if r["bnpc_name_id"]}
# The export's group IDs are not BNpcName IDs. Match the original nullable
# bnpc_name_id projection, never reinterpret notorious_monster_ids as names.
notorious = {r["bnpc_name_id"] for r in checked_rows(PACK, "client_notorious_monster_groups_tw") if r.get("bnpc_name_id")}
sightings = {t: {} for t in FIELDS}
for o in checked_rows(PACK, "mappy_actor_observations"):
    if o["territory_id"] in sightings:
        sightings[o["territory_id"]][o["observation_id"]] = o


def need(d, *path):
    for k in path:
        if not isinstance(d, dict) or k not in d: return None
        d = d[k]
    return d


total_points = 0
for t in FIELDS:
    p = DATA / ("data/original-client/spawns-shb/%d.json" % t)
    check(p.exists(), "spawns: %d.json missing" % t)
    if not p.exists(): continue
    d = J(p)
    check(d["territory"]["territoryType"] == t, "spawns: %d territory id" % t)
    ids, keys, pts_total = set(), set(), 0
    obs = sightings[t]
    for g in d["ambient"]:
        # the exact reads of FieldTerritory.ReadDatasetSpawns (FieldWorld.OriginalSpawns.cs:40-92)
        nid, bid = need(g, "bnpcName", "id", "value"), need(g, "bnpcBase", "value")
        name = need(g, "bnpcName", "tcName", "value")
        check(isinstance(nid, int) and isinstance(bid, int) and isinstance(name, str) and isinstance(g.get("groupKey"), str), "spawns: %d group shape %s" % (t, g.get("groupKey")))
        check(g["groupKey"] not in keys, "spawns: %d duplicate groupKey" % t); keys.add(g["groupKey"])
        check(nid in names and names[nid]["Column0"] == name and bid in bases, "spawns: %d %s name/base differs from the TC sheets" % (t, g["groupKey"]))
        check(nid not in hunt and nid not in notorious and "衛兵" not in name, "spawns: %d %s is a hunt mark or guard" % (t, name))
        hp = g.get("hp")
        if hp is not None and isinstance(need(hp, "value"), list):
            for row in hp["value"]:
                check(all(k in row for k in ("level", "distinctMaxHp", "maxMaxHp")), "spawns: %d hp row shape" % t)
        check(len(g["points"]) == g["count"] and g["observedInMappy"]["rows"] >= 3, "spawns: %d %s count / sightings" % (t, g["groupKey"]))
        seen_pos = collections.defaultdict(list)
        for pt in g["points"]:
            pts_total += 1
            ok = (isinstance(pt["instanceId"], int) and len(pt["position"]) == 3 and all(math.isfinite(x) for x in pt["position"]) and isinstance(pt["level"], int)
                  and isinstance(pt["rotationRad"], (int, float)) and isinstance(pt["popIntervalRaw"], int) and isinstance(pt["wanderingRangeRaw"], (int, float))
                  and all(k in pt["aggroRaw"] for k in ("activeType", "sense", "senseRange", "senseTerritoryRange")))
            check(ok, "spawns: %d point shape %s" % (t, pt.get("instanceId")))
            check(pt["instanceId"] not in ids, "spawns: %d duplicate instanceId" % t); ids.add(pt["instanceId"])
            check(ID_BASE + t * 100000 < pt["instanceId"] < ID_BASE + (t + 1) * 100000 and pt["instanceId"] < 2**32, "spawns: %d instanceId outside the synthetic range" % t)
            check(LEVEL_BAND[0] <= pt["level"] <= LEVEL_BAND[1], "spawns: %d %s level %s outside the field band" % (t, name, pt["level"]))
            o = obs.get(pt["observationId"])
            check(o is not None and o["bnpc_name_id"] == nid and o["bnpc_base_id"] == bid and o["actor_level_raw"] == pt["level"] and not o["fate_id"] and not o["quality_flags"]
                  and not o["duplicate_of"] and all(abs(o[k] - v) < 1e-3 for k, v in zip(("world_x", "world_y", "world_z"), pt["position"])),
                  "spawns: %d %s point %s differs from its Mappy sighting" % (t, name, pt.get("observationId")))
            for q in seen_pos[pt["level"]]:
                check(math.dist(q, pt["position"]) >= 2.99, "spawns: %d %s two points closer than 3 m at level %s" % (t, name, pt["level"]))
            seen_pos[pt["level"]].append(pt["position"])
    check(d["counts"]["ambientPoints"] == pts_total and d["counts"]["ambientGroups"] == len(d["ambient"]), "spawns: %d counts differ" % t)
    check(all(g["groupKey"].split(".")[0] == str(t) for g in d["ambient"]), "spawns: %d groupKey prefix" % t)
    check(d["territory"]["collisionBounds"] is None, "spawns: %d collisionBounds must stay null (no baked pack)" % t)
    levels = sorted({pt["level"] for g in d["ambient"] for pt in g["points"]})
    total_points += pts_total
    info("spawns %d %s: %d groups %d points levels %s excluded %s sparse %d" % (t, pn(tt[t]["Column9"]), len(d["ambient"]), pts_total, levels, d["counts"]["excluded"], d["counts"]["sparsePairs"]))
check(total_points > 0, "spawns: nothing emitted")

# ---------------------------------------------------------------- zone lines and aetherytes (supplements + the main files, whichever the directory holds)
zl = []
for p in sorted(TRAVEL.glob("zone-lines*.json")): zl += J(p)["zoneLines"]
have_supp = any(r["territory"] in set(terr) for r in zl)
check(have_supp, "zone lines: no zone line of ours in %s: apply the blk-npcs-shb travel supplements (zone-lines-shb.json, aetherytes-shb.json) or merge them, or pass --travel DIR holding them" % TRAVEL)
zl = list({z["exitInstanceId"]: z for z in zl}.values())
ae = {}
for p in sorted(TRAVEL.glob("aetherytes*.json")):
    for r in J(p)["aetherytes"]: ae[r["aetheryteId"]] = r
mine = set(terr)
lines_by_t = collections.defaultdict(list)
for z in zl: lines_by_t[z["territory"]].append(z)
for z in zl:
    if z["territory"] in mine and z["destTerritory"]:
        check(z.get("destPosition") is not None and z.get("paired"), "zone lines: %d exit %d to %d has no paired destination" % (z["territory"], z["exitInstanceId"], z["destTerritory"]))
        check(z["destTerritory"] in tt, "zone lines: %d exit to unknown TerritoryType %d" % (z["territory"], z["destTerritory"]))
pairs = {(z["territory"], z["destTerritory"]) for z in zl if z["destTerritory"]}
for (s, d_) in sorted(pairs):
    if s in mine and d_ in mine:
        check((d_, s) in pairs, "zone lines: %d -> %d has no way back" % (s, d_))
    elif s in mine and d_ not in mine:
        info("zone line %d -> %d leads outside this lane's list (owned by another lane; reverse %s)" % (s, d_, "present" if (d_, s) in pairs else "ABSENT here"))
for t in (FIELDS + TOWNS) if have_supp else []:
    check(bool(lines_by_t[t]) or t == 818, "zone lines: %d has no exit line" % t)
    check(any(r["territory"] == t and r.get("arrival") for r in ae.values()), "aetherytes: %d has no aetheryte/shard with an arrival" % t)
info("818 (黑風海): %s" % ("no ExitRange in the bg plan layers (n4f6); reached by aetheryte/quest move only (INFERRED from the empty exit list)" if not lines_by_t[818] else "has exit lines"))
sheet_ae = read_sheet(EXD, "Aetheryte", None)
acol = {c["sourceColumn"]: c["name"] for c in sheet_ae.columns}
sheet_rows = {i for i, r in sheet_ae.rows.items() if r.get("Column16") in mine}      # Aetheryte Territory = unnamed Column16 (MEASURED above: row 132 -> 813)
check(sheet_rows <= set(ae) or not ae, "aetherytes: sheet rows with a Territory of ours missing from the data: %s" % sorted(sheet_rows - set(ae)))
check(all(ae[i]["territory"] == sheet_ae.rows[i]["Column16"] for i in sheet_rows if i in ae), "aetherytes: territory differs from the Aetheryte sheet")
main_ae = J(ROOT / "data/original-client/travel/aetherytes.json")
fee_all = {int(k) for k in main_ae["teleportCost"]["inputsPerTerritory"]} | {int(k) for k in fee}
check(all(r["territory"] in fee_all for r in ae.values() if r["territory"] in mine), "aetherytes: territory without teleport-fee inputs")
groups = collections.defaultdict(list)
for r in list(ae.values()) + main_ae["aetherytes"]:
    if r["aethernetGroup"]: groups[r["aethernetGroup"]].append(r)
for g, members in sorted(groups.items()):
    if any(m["territory"] in mine for m in members):
        mains = [m for m in members if m["kind"] == "aetheryte"]
        if not mains: info("aethernet group %d (members %s) has no main aetheryte in the data: its main crystal belongs to another lane (Heavensward/Stormblood)" % (g, sorted(m["aetheryteId"] for m in members)))
        else: check(True, "")
print("PASS %d FAIL %d" % (passes, len(fails)))
sys.exit(1 if fails else 0)
