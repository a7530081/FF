"""Offline crosswalk of two historical duty records and community HP tables.

Numbers refer to old body identities. No server configuration, current-patch
prediction, save data or network access. Source notes are in within-version.md.
"""
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
import json
from statistics import median

from check_references import DATA, PROFILE, SPAWNS, read


@dataclass(frozen=True)
class Pair:
    zone: int
    name: int
    base: int
    old: int
    ref: int


# Use one actor identity per name. The other 441 (lane, base 1355) repeats
# 154's HP pair AND the add's name, so it is only a consistency check.
CALIBRATION = (
    Pair(1039, 154, 1359, 2011, 1340),
    Pair(1039, 441, 271, 703, 467),
    Pair(1039, 442, 270, 6545, 6248),
    Pair(1040, 431, 1363, 2528, 2420),
    Pair(1040, 434, 1366, 2528, 2420),
    Pair(1040, 427, 274, 8116, 7768),
)
# Only the 274/Steward comparison is external to the opt-in community rows.
# Unlike a live table, this file cannot enable an actor or change a placement.
SOURCES = {
    (154, 1359): ("seedkin", "normal"), (441, 1355): ("seedkin", "normal"),
    (441, 271): ("seedkin", "add"), (442, 270): ("seedkin", "mid"),
    (431, 1363): ("beastkin", "normal"), (434, 1366): ("ashkin", "normal"),
}
# (name, legacy base, old HP, layer). Deliberately no new encounter bodies.
TARGETS = (
    (633, 276, 1264, "LVD_BNPC_00"),
    (428, 275, 8952, "LVD_BNPC_01"),
    (428, 258, 1119, "LVD_BNPC_BossBattle"),
    (423, 272, 17904, "LVD_BNPC_01"),
    (426, 273, 7385, "LVD_BNPC_01"),
    (422, 255, 13204, "LVD_BNPC_BossBattle"),
)


def nearest(q):
    """Round a positive rational to the nearest integer, ties upwards."""
    return (2 * q.numerator + q.denominator) // (2 * q.denominator)


def compare(pairs):
    """Leave a whole HP pair out after deduplicating names and repeated pairs."""
    names = {}
    groups = defaultdict(set)
    zones = set()
    for p in pairs:
        if any(type(x) is not int or not 0 < x < 2**31
               for x in (p.zone, p.name, p.base, p.old, p.ref)):
            raise ValueError("invalid anchor")
        zones.add(p.zone)
        if names.setdefault(p.name, p) != p:
            raise ValueError("ambiguous body or HP for one name")
        groups[p.old, p.ref].add(p.name)
    if len(zones) != 1 or len(groups) < 2:
        raise ValueError("need at least two distinct pairs from one duty")
    factors = {k: Fraction(k[1], k[0]) for k in sorted(groups)}
    folds = []
    for key in factors:
        old, ref = key
        # Never give the held numeric value to the estimator. If a repeated
        # value maps to a different partner, the pair is ambiguous as well.
        train = [rate for (x, y), rate in factors.items() if x != old and y != ref]
        if not train:
            raise ValueError("no independent value for holdout")
        guess = nearest(old * median(train))
        folds.append(dict(names=sorted(groups[key]), old=old, reference=ref,
                          training_pairs=len(train), predicted=guess, error=guess-ref))
    # Intersect the exact intervals for nearest-integer rounding. This tests
    # arithmetic compatibility only; the game's own rounding is not asserted.
    low = max(Fraction(2*y-1, 2*x) for x, y in factors)
    high = min(Fraction(2*y+1, 2*x) for x, y in factors)
    return dict(zone=zones.pop(), unique_names=len(names), unique_pairs=len(groups),
                compatible=low < high, folds=folds)


def _check_sources(profile):
    """Check only the identities used here, not a global sample count."""
    if profile["schema"] != "duty-hp-reference-v1":
        raise ValueError("unknown profile")
    for z, cfc, lv, sync, key in ((1039, 1, 24, 27, "pre61-toto"), (1040, 6, 28, 31, "pre61-manor")):
        duty = read(DATA / "duties" / f"cfc-{cfc}.json")["duty"]
        if tuple(duty[k] for k in ("cfc", "territoryType", "levelRequired", "levelSync",
                                  "totalPlayers", "parties", "dutyClass")) != (cfc, z, lv, sync, 4, 1, "dungeon"):
            raise ValueError("unexpected mission or party")
        source = profile["historicalSources"][key]
        if (source["cfc"], source["sync"]) != (cfc, sync) or not source["url"].startswith("https://forums.somethingawful.com/"):
            raise ValueError("changed historical source")
        doc = read(SPAWNS / f"{z}.json")
        if (doc["territory"]["territoryType"], doc["territory"]["bg"]) != (z, duty["bg"]):
            raise ValueError("wrong map")
        bodies = defaultdict(list)
        for g in doc["ambient"]:
            bodies[g["bnpcName"]["id"]["value"], g["bnpcBase"]["value"]].extend(g["points"])

        def check(name, base, layer=None):
            points = bodies[name, base]
            ids = {p["instanceId"] for p in points}
            if not points or len(ids) != len(points) or any(
                    p["level"] != lv or (layer and p["layer"] != layer) for p in points):
                raise ValueError(f"invalid legacy identity {z}/{name}/{base}")
            return ids

        def matched(section, name, base):
            return [r for r in profile[section] if (r["territory"], r["name"], r["base"]) == (z, name, base)]

        def history(name, base, hp, role):
            ids = check(name, base)
            rs = matched("historicalRows", name, base)
            if len(rs) != 1 or ids != {rs[0]["instance"]} or (
                    rs[0]["hp"], rs[0]["level"], rs[0]["role"], rs[0]["source"]) != (hp, lv, role, key):
                raise ValueError(f"historical identity changed {name}/{base}")

        for pair in (*CALIBRATION, Pair(1039, 441, 1355, 2011, 1340)):
            if pair.zone != z:
                continue
            if (pair.name, pair.base) == (427, 274):
                history(pair.name, pair.base, pair.old, "mid")
                continue
            known = check(pair.name, pair.base)
            source_key, role = SOURCES[pair.name, pair.base]
            rs = matched("rows", pair.name, pair.base)
            if (not rs or len({r["instance"] for r in rs}) != len(rs) or
                    not profile["sources"][source_key]["url"].endswith("/" + source_key.capitalize()) or
                    any(r["instance"] not in known or (r["level"], r["hp"], r["source"], r["role"]) !=
                        (lv, pair.ref, source_key, role) or r.get("estimated") or "phase" in r for r in rs)):
                raise ValueError(f"reference changed {pair.name}/{pair.base}")
        if z == 1040:
            for name, base, hp, layer in TARGETS:
                check(name, base, layer)
                if name in (423, 426, 422):
                    history(name, base, hp, "final" if name == 422 else "mid")


def diagnostic(profile=None):
    _check_sources(read(PROFILE) if profile is None else profile)
    result = {}
    for zone in (1039, 1040):
        pairs = [p for p in CALIBRATION if p.zone == zone]
        row = compare(pairs)
        row["estimates"] = []
        if zone == 1040 and row["compatible"]:
            for name, base, hp, _ in TARGETS:
                # Spread across independent observed pairs, not a confidence
                # interval. A same-name anchor is never a prediction target.
                if any(p.name == name for p in pairs):
                    raise ValueError("training actor reused")
                values = [nearest(Fraction(hp * f["reference"], f["old"])) for f in row["folds"]]
                row["estimates"].append(dict(name=name, base=base, old=hp, low=min(values), high=max(values)))
        result[zone] = row
    return result


if __name__ == "__main__":
    print(json.dumps(dict(scope="legacy bodies only, unverified patch, no runtime use",
                          duties=diagnostic()), indent=2))
