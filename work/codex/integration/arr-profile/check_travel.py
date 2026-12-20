"""Check route evidence for the two inter-city handoffs without opening a character file.

This checks only travel prerequisites. It never books a flight, modifies a profile
or infers that a quest used to prepare a test character also supplied its parents.
"""
from collections import deque
from dataclasses import dataclass
from functools import cache
from pathlib import Path
import argparse
import json
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "work/original-client-run"))
import content_profiles as profiles

CITIES = ("uldah", "gridania", "limsa")
ENVOYS = frozenset((66043, 66064, 66082))


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def table(relative):
    p = ROOT / "data" / relative
    require(p.resolve(strict=True) == p, "unexpected data source")
    return json.loads(p.read_bytes())


def quest(qid):
    return table(f"story/msq/quests/{qid}.json")


def chain():
    legs = {}
    for first, bridge, next_id in ((65781, 66212, 66213), (66213, 66214, 66196)):
        a, b, c = [quest(k) for k in (first, bridge, next_id)]
        for left, right in ((a, b), (b, c)):
            require([x["id"] for x in right["requirements"]["previousQuests"]] == [left["id"]],
                    "quest dependency changed")
            require(left["target"]["id"] == right["issuer"]["id"] and
                    left["target"]["placement"]["territoryId"] == right["issuer"]["placement"]["territoryId"],
                    "different handoff NPC or area")
        legs[first] = (a["target"]["placement"]["territoryId"], b["target"]["placement"]["territoryId"])
    return legs


@dataclass(frozen=True)
class Trip:
    source: int
    destination: int
    cost: int
    requires: frozenset


@cache
def trips():
    rows = table("original-client/travel/warps.json")["warps"]
    out = {}
    for w in rows:
        key = w["warpRow"]
        if key not in range(131101, 131108):
            continue
        holder, = w["holders"]
        placement, = holder["placements"]
        t = Trip(holder["territory"], w["destTerritory"], holder["gil"], frozenset(holder["requiredQuests"]))
        require(key not in out and t.requires == ENVOYS and holder["completeParam"] == 2
                and holder["subtype"] == "fare-transport" and holder["classLevel"] == 0
                and placement["instanceId"] > 0 and not placement["festival"]
                and (w["warpCondition"], t.cost) == ((9, 120) if key != 131107 else (10, 80)),
                "unexpected fare, holder or prerequisite")
        out[key] = t
    require(len(out) == 7 and (out[131107].source, out[131107].destination) == (140, 129),
            "incomplete travel reference")
    # The current rules register six airship desks. The ferry is table evidence only.
    del out[131107]
    require({(v.source, v.destination) for v in out.values()} ==
            {(a, b) for a in (128, 130, 132) for b in (128, 130, 132) if a != b}, "city legs changed")
    return out


@cache
def reach(origin):
    # An edge means only that zone data declares a transition. Do not claim it is walkable.
    rows = table("original-client/travel/zone-lines.json")["zoneLines"]
    pending, found = deque([origin]), {origin}
    while pending:
        current = pending.popleft()
        for r in rows:
            dest = r["destTerritory"]
            if r["territory"] == current and dest and r.get("destPosition") and dest not in found:
                pending.append(dest)
                found.add(dest)
    return found


def route(source, dest, completed, attuned, gil, env):
    if source == dest:
        return "here", 0
    if env.get("OF_CITY_FLIGHT") == env.get("OF_CITY_FLIGHT_CONFIRM") == "1":
        for row, t in trips().items():
            if t.source == source and t.destination == dest and t.requires.intersection(completed) and t.cost <= gil:
                return f"flight-{row}", t.cost
    if dest in reach(source):
        return "zone-link-candidate", None
    crystals = table("original-client/travel/aetherytes.json")["aetherytes"]
    for c in crystals:
        if (c["kind"] == "aetheryte" and not c.get("invisible") and c["aetheryteId"] in attuned
                and dest in reach(c["territory"])):
            return f"teleport-candidate-{c['aetheryteId']}", None
    return "no-verified-link", None


def verify():
    legs = chain()
    require(legs == {65781: (128, 132), 66213: (132, 130)}, "different next cities")
    require([q["id"] for q in quest(66209)["requirements"]["previousQuests"]] == [66064],
            "unexpected Ul'dah prerequisite")
    for city in CITIES:
        for duty in ("tamtara", "copperbell"):
            label = f"{city}-{duty}"
            ordinary = profiles.resolve({profiles.SELECTOR: label})
            checked = profiles.resolve({profiles.SELECTOR: label+"-check"})
            require(route(130, 128, {66064}, set(), 120, ordinary)[0] == "no-verified-link", "travel leaked")
            for row, t in trips().items():
                for passed in ENVOYS:
                    require(route(t.source, t.destination, {passed}, set(), 120, checked) ==
                            (f"flight-{row}", 120), "valid ticket not found")
                require(not route(t.source, t.destination, ENVOYS, set(), 119, checked)[0].startswith("flight-"),
                        "insufficient balance accepted")
                require(not route(t.source, t.destination, {66209, 65781}, set(), 120, checked)[0].startswith("flight-"),
                        "completion of a later quest is not a pass")
    env = profiles.resolve({profiles.SELECTOR: "uldah-tamtara-check"})
    # Minimum registration fixture from isolated run 7. No account or save access.
    require(route(130, 128, {66209}, {9, 33, 34}, 99999, env)[0] == "no-verified-link",
            "review the synthetic role's route before another live test")
    require(route(130, 128, set(), {8}, 0, env)[0] == "teleport-candidate-8", "missed alternative")
    require(route(129, 128, set(), set(), 0, env)[0] == "zone-link-candidate", "adjacent decks")
    require(route(128, 128, set(), set(), 0, env) == ("here", 0), "same location")
    print("PASS three cities, six profiles, six desks, three eligible origins, insufficient funds, later-quest rejection")
    print("BLOCKED isolated run 7: 65781 turn-in in 128, no verified link from 130. Ferry also requires an envoy.")
    print("Static evidence only. No quest, walking, fare or teleport executed.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--city", choices=CITIES)
    ap.add_argument("--duty", choices=("tamtara", "copperbell"))
    ap.add_argument("--territory", type=int)
    ap.add_argument("--gil", type=int)
    ap.add_argument("--completed", nargs="*", type=int, default=[])
    ap.add_argument("--attuned", nargs="*", type=int, default=[])
    args = ap.parse_args()
    if len(sys.argv) == 1:
        verify()
        return 0
    if not args.city or not args.duty or not args.territory or args.gil is None or args.gil < 0:
        ap.error("provide --city, --duty, --territory and --gil together")
    env = profiles.resolve({profiles.SELECTOR: f"{args.city}-{args.duty}-check"})
    qid = 65781 if args.duty == "tamtara" else 66213
    src = args.territory
    remaining = args.gil
    for dest in chain()[qid]:
        result, fee = route(src, dest, set(args.completed), set(args.attuned), remaining, env)
        print(src, "->", dest, result)
        if fee is None:
            print("Verify actual travel separately before a live handoff.")
            return 2 if result == "no-verified-link" else 3
        remaining -= fee
        src = dest
    print("Eligible for the listed fares only. Quest state and physical interaction still required.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
