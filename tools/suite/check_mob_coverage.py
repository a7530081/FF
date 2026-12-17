"""Static coverage of OriginalFront ambient spawn inputs, before floor checks and encounter scripts."""
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/original-client"


def read(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def classify(actions, base):
    usable = [a for a in actions if not a.get("bases") or base in a["bases"]]
    if not usable:
        return "fallback"
    specials = [a for a in usable if not a["isAuto"]]
    if not specials:
        return "auto_only"
    return "cast" if any(a.get("castSeconds", 0) > 0 for a in specials) else "instant_only"


def sense(raw):
    if raw["activeType"] == 1:
        return "passive"
    for i, kind in enumerate(raw["sense"]):
        if kind in (1, 2):
            ranges = raw["senseRange"]
            if i >= len(ranges) or ranges[i] <= 0:
                return "missing_range"
            return ("vision" if kind == 1 else "hearing") + ":" + str(float(ranges[i]))
    return "no_supported_sense"


def audit():
    skills = read(DATA / "monster-skills.json")["mobs"]
    hunts = read(ROOT / "config/travel/field-hunts.json")
    totals = {}
    for path in sorted((DATA / "spawns").rglob("*.json")):
        if not path.stem.isdecimal():
            continue
        doc = read(path)
        zone = doc["territory"]["territoryType"]
        if zone != int(path.stem):
            raise ValueError(path)
        overrides = {e.get("bnpcName") for route in hunts
                     if route["dungeon"]["id"].startswith(f"field-hunt.{zone}")
                     for stage in route["stages"] for e in stage["enemies"]}
        kits, senses, unresolved = Counter(), Counter(), Counter()
        for g in doc["ambient"]:
            name = g["bnpcName"]["id"]["value"]
            base = g["bnpcBase"]["value"]
            kind = "review_override" if name in overrides else classify(
                skills.get(str(name), {}).get("actions", []), base)
            kits[kind] += len(g["points"])
            for point in g["points"]:
                raw = point["aggroRaw"]
                detection = sense(raw)
                senses[detection] += 1
                if detection in ("no_supported_sense", "missing_range"):
                    key = ",".join(f"{code}@{r}" for code, r in zip(raw["sense"], raw["senseRange"]))
                    unresolved[key] += 1
        key = path.relative_to(DATA / "spawns").as_posix()
        totals[key] = dict(placements=sum(kits.values()), skills=kits, detection=senses, unresolved=unresolved)
    return totals


if __name__ == "__main__":
    zones = audit()
    summary = {}
    for group in ("field", "encounters"):
        subset = [v for k, v in zones.items() if k.startswith("encounters/") == (group == "encounters")]
        summary[group] = dict(files=len(subset), placements=sum(v["placements"] for v in subset))
        for key in ("skills", "detection", "unresolved"):
            summary[group][key] = sum((v[key] for v in subset), Counter())
    print(json.dumps(dict(summary=summary, zones=zones), sort_keys=True, indent=2))
