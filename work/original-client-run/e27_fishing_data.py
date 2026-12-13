"""E27 c5-sys-fishing: build/check the fishing candidate data (DATA ONLY, no wire, no rules).

Lane: work/e27/lanes/c5-sys-fishing/STATUS.md. Inert: nothing in the host or front reads the output, and
register.json says enabled:false. This module never chooses a catch: the TC sheets list which items a
FishingSpot can yield, but no local sheet gives bait compatibility, bite rate, hook timing, weather or time
windows, so those stay OPEN and fishing stays closed.

Sources (read-only): the installed TC sheets (env E27_TC_EXD overrides the default folder) via
tools/job_audit/local_excel.py; column indices are checked against the R10 reference schema header hashes
(env E27_TC_SCHEMA). Item names verbatim from the Item sheet; place names verbatim from PlaceName.

  python -I -B -X utf8 e27_fishing_data.py build   # rewrite data/original-client/e27-sys-fishing/spots.json
  python -I -B -X utf8 e27_fishing_data.py check   # offline: file consistency (+ sheet regeneration if sheets exist)
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPO = Path(os.environ.get("E27_REPO", str(ROOT)))  # tools/ and data/ readers; output always next to this file
OUT = ROOT / "data" / "original-client" / "e27-sys-fishing" / "spots.json"
TC = Path(os.environ.get("E27_TC") or REPO.resolve().parent / "FINAL FANTASY XIV TC")
EXD = Path(os.environ.get("E27_TC_EXD") or os.environ.get("TC_EXD") or TC / "素材提取/named_tables/exd")
SCHEMA = Path(os.environ.get("E27_TC_SCHEMA",
              TC / "FFXIV_TW73_R10_2026-12-10/legacy/r6/catalog/schema"))

# Source column indices (R10 EXDSchema names are community inferences; see "measured" below for which ones
# were resolved against real values in this lane).
FS_COLS = {"GatheringLevel": 0, "FishingSpotCategory": 4, "TerritoryType": 6, "X": 9, "Z": 10, "Radius": 11,
           "PlaceName": 23, **{f"Item[{i}]": 13 + i for i in range(10)}}
FP_COLS = {"Item": 4, "FishingSpot": 10}
BAIT_COLS = {"Item": 0}
ACTION_COLS = {"Name": 0, "ClassJob": 10, "ClassJobLevel": 12, "IsPlayerAction": 67}
FSH_CLASSJOB = 18  # ClassJob row 18 漁師 (MEASURED by lane doh-FSH; re-read below from ClassJob col 0)

# 漁師 class quests Lv5-50 that hand over fish (item ids MEASURED: each id occurs in
# data/story/quests/quests/<quest>.json; counts and the trade rule belong to lane doh-FSH).
QUEST_FISH = {66644: 4870, 66645: 4874, 66646: 4930, 66647: 4882, 66648: 4955, 66649: 4963,
              66650: 4898, 66651: 5033, 66652: 4905, 66653: 5040, 66654: 4917}

OPEN = [
    "bait-compatibility: FishingBaitParameter has one column (Item); no local sheet links bait to fish",
    "bite/hook: no sheet gives bite rate, bite timing, hook type or tug; FishParameter Unknown1 (=2000 on samples) meaning unknown",
    "conditions: FishingSpot Item[] carries no per-fish condition (weather/time/bait chain); FishParameter IsHidden (col 8, meaning INFERRED) is true for some candidates, e.g. row 214 item 7705, so not every listed item can be assumed catchable",
    "X/Z/Radius units unverified (raw values e.g. 1094/1058/400); no distance rule is built on them",
    "wire: fishing cast/bite/hook/quit packets and the fishing event handler type are in no docs/original-client-*-packets.md",
]


def _sheet(name, cols, rows=None):
    sys.path.insert(0, str(REPO / "tools" / "job_audit"))
    from local_excel import read_sheet  # noqa: E402
    exh = EXD / (name + ".exh")
    h = hashlib.sha256(exh.read_bytes()).hexdigest()
    ref = json.loads((SCHEMA / (name + ".json")).read_text("utf-8"))
    if h != ref["header_sha256"]:
        raise SystemExit(f"{name}.exh sha256 {h} != R10 schema header {ref['header_sha256']}")
    named = {f["original_index"]: f["name"] for f in ref["fields"]}
    for label, idx in cols.items():
        if named.get(idx) != label:
            raise SystemExit(f"{name} column {idx} is {named.get(idx)!r} in R10, expected {label!r}")
    s = read_sheet(EXD, name, row_ids=rows, source_columns=set(cols.values()))
    back = {c["sourceColumn"]: c["name"] for c in s.columns}
    inv = {v: k for k, v in cols.items()}
    out = {k: {inv[sc]: r[n] for sc, n in back.items()} for k, r in s.rows.items()}
    return out, {"sheet": name, "exhSha256": h}


def build() -> dict:
    spots, s1 = _sheet("FishingSpot", FS_COLS)
    fparam, s2 = _sheet("FishParameter", FP_COLS)
    bait, s3 = _sheet("FishingBaitParameter", BAIT_COLS)
    action, s4 = _sheet("Action", ACTION_COLS)
    sys.path.insert(0, str(REPO / "tools" / "job_audit"))
    from local_excel import read_sheet  # noqa: E402
    item_name = {k: list(r.values())[0] for k, r in read_sheet(EXD, "Item", source_columns={9}).rows.items()}
    place_name = {k: list(r.values())[0] for k, r in read_sheet(EXD, "PlaceName", source_columns={0}).rows.items()}
    cj = read_sheet(EXD, "ClassJob", row_ids={FSH_CLASSJOB}, source_columns={0}).rows[FSH_CLASSJOB]
    placed, unplaced = [], []
    for sid in sorted(spots):
        r = spots[sid]
        cands = [r[f"Item[{i}]"] for i in range(10) if r[f"Item[{i}]"]]
        if not r["TerritoryType"]:
            unplaced.append(sid)
            continue
        if not cands:
            unplaced.append(sid)
            continue
        placed.append({"spot": sid, "territory": r["TerritoryType"], "placeName": r["PlaceName"],
                       "placeNameText": place_name.get(r["PlaceName"], ""), "gatheringLevel": r["GatheringLevel"],
                       "category": r["FishingSpotCategory"], "xzRadiusRaw": [r["X"], r["Z"], r["Radius"]],
                       "candidates": [[i, item_name.get(i, "")] for i in cands]})
    by_item = {}
    for p in placed:
        for i, _ in p["candidates"]:
            by_item.setdefault(i, []).append(p["spot"])
    quest_fish = []
    for q, i in QUEST_FISH.items():
        fp = [k for k, r in fparam.items() if r["Item"] == i]
        quest_fish.append({"quest": q, "item": i, "itemName": item_name.get(i, ""), "spots": by_item.get(i, []),
                           "fishParameterRows": fp, "fishParameterSpot": [fparam[k]["FishingSpot"] for k in fp]})
    baits = [[k, r["Item"], item_name.get(r["Item"], "")] for k, r in sorted(bait.items()) if r["Item"]]
    fsh_actions = [[k, r["Name"], r["ClassJobLevel"]] for k, r in sorted(action.items())
                   if r["ClassJob"] == FSH_CLASSJOB and r["IsPlayerAction"] and r["Name"]]
    return {"schema": "e27-sys-fishing/spots/1", "enabled": False,
            "label": "TC sheet data; candidates are what FishingSpot lists, NOT a catch rule; not verified in the client",
            "sources": [s1, s2, s3, s4], "classJob": [FSH_CLASSJOB, list(cj.values())[0]],
            "counts": {"sheetRows": len(spots), "placed": len(placed), "unplacedOrEmpty": len(unplaced)},
            "unplacedOrEmpty": unplaced, "open": OPEN, "questFish": quest_fish, "baits": baits,
            "fshPlayerActions": fsh_actions, "spots": placed}


def dump(d: dict) -> str:
    """Deterministic, diff-friendly: one line per scalar key, one line per list element for the long lists."""
    c = lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":"))
    parts = []
    for k, v in d.items():
        if k in ("questFish", "baits", "fshPlayerActions", "spots", "sources", "open"):
            parts.append(f" {c(k)}: [\n" + ",\n".join("  " + c(x) for x in v) + "\n ]")
        else:
            parts.append(f" {c(k)}: {c(v)}")
    return "{\n" + ",\n".join(parts) + "\n}\n"


def check_file(d: dict) -> list[str]:
    err = []
    reg = json.loads(OUT.with_name("register.json").read_text("utf8"))
    if reg.get("enabled") is not False or reg.get("consumers") != [] or reg.get("switch") is not None:
        err.append("fishing register must remain inert")
    if d.get("enabled") is not False:
        err.append("enabled must be false")
    ids = [s["spot"] for s in d["spots"]]
    if len(ids) != len(set(ids)) or ids != sorted(ids):
        err.append("spot ids not unique/sorted")
    if d["counts"]["placed"] != len(ids) or d["counts"]["placed"] + d["counts"]["unplacedOrEmpty"] != d["counts"]["sheetRows"]:
        err.append("counts do not add up")
    for s in d["spots"]:
        if not s["territory"] or not s["candidates"]:
            err.append(f"spot {s['spot']} placed without territory/candidates")
        if any(not n for _, n in s["candidates"]):
            err.append(f"spot {s['spot']} candidate without a TC name")
    items = json.loads((REPO / "data/original-client/items/items.json").read_text("utf-8"))
    known = {}
    for it in items.get("rows", []):
        if isinstance(it, dict) and "id" in it:
            known[it["id"]] = it.get("name")
    if not known:
        err.append("items.json has no usable rows: quest-fish name cross-check cannot run")
    for qf in d["questFish"]:
        qp = REPO / "data/story/quests/quests" / f"{qf['quest']}.json"
        if not qp.exists() or str(qf["item"]) not in qp.read_text("utf-8"):
            err.append(f"quest {qf['quest']} does not mention item {qf['item']}")
        if qf["item"] in known and known[qf["item"]] != qf["itemName"]:
            err.append(f"item {qf['item']} name {qf['itemName']!r} != items.json {known[qf['item']]!r}")
    return err


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "check"
    if cmd == "build":
        OUT.write_text(dump(build()), encoding="utf-8", newline="\n")
        print("wrote", OUT)
        return 0
    d = json.loads(OUT.read_text("utf-8"))
    err = check_file(d)
    if (EXD / "FishingSpot.exh").exists() and (SCHEMA / "FishingSpot.json").exists():
        if dump(build()) != OUT.read_text("utf-8"):
            err.append("spots.json differs from a fresh build from the TC sheets")
    else:
        print("OPEN: TC sheets or R10 reference schema missing")
        return 1 if err else 2
    for e in err:
        print("FAIL", e)
    print("E27 FISHING DATA", "OK" if not err else f"{len(err)} errors")
    return 1 if err else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
