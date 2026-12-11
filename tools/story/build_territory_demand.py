"""Bake priority list for the territory-bake agent: which map (bg scene) the MSQ chain needs next.

Reads data/story/msq/chain.json and data/story/msq/quests/<id>.json (read-only), the local TC TerritoryType and
PlaceName sheets (read-only, same reader as build_msq.py) and the directory listing of
state/conversion-cache/territories (read-only). Writes data/story/msq/territory-demand.json.

The classification mirrors src/Reimagined.Runs/StoryQuests.cs (StoryBook.Compile / Serve) and
src/Reimagined.Server/StoryQuestHost.cs (Serve) so that the "territory-not-built" count equals the server's own
check (tests/Reimagined.Server.Checks/StoryChecks.cs, story_route_coverage_in_chain_order_with_blocked_reasons).

Run: py -3 tools/story/build_territory_demand.py
"""
from __future__ import annotations

import collections
import datetime
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _msq_schema as S  # noqa: E402

PROJECT = Path(__file__).resolve().parents[2]
MSQ = PROJECT / "data/story/msq"
CACHE = PROJECT / "state/conversion-cache/territories"
INSTALL = Path("D:/Download/FINAL FANTASY XIV TC")
EXD = INSTALL / "素材提取/named_tables/exd"
SCHEMA_TT = PROJECT / "state/test-work/story-schemas/TerritoryType.yml"
OUT = MSQ / "territory-demand.json"

# Mirror of TerritoryCatalog.Load (src/Reimagined.Server/Territories.cs): the packs data/territories/served-index.json
# serves (tools/server/build_served_index.py; towns, fields, indoor areas), each only when
# state/conversion-cache/territories/<bg>/collision/collision.rcol and scene/markers.json exist.
SERVED_INDEX = PROJECT / "data/territories/served-index.json"
SERVED = sorted((e["territoryId"], bg) for bg, e in json.loads(SERVED_INDEX.read_text("utf-8"))["territories"].items() if e.get("served"))
QUEST_BATTLE_USE = 9  # TerritoryType.TerritoryIntendedUse of QuestBattle variants: never mapped onto an open map by Serve
ROUTES = {  # key -> (chain route, start ClassJob id, label)
    "uldah-thm": ("uldah", 7, "Ul'dah, start class THM (ClassJob 7; 咒術士 variant of group 20:uldah)"),
    "uldah-gla": ("uldah", 1, "Ul'dah, start class GLA (ClassJob 1; 劍術士 variant of group 20:uldah)"),
    "limsa": ("limsa", 26, "Limsa Lominsa, start class ACN (ClassJob 26; 巴術士 variant of group 20:limsa; the other variant is MRD 3)"),
    "gridania": ("gridania", 6, "Gridania, start class CNJ (ClassJob 6; 幻術士 variant of group 20:gridania; others LNC 4, ARC 5)"),
}


def load(path: Path):
    return json.loads(path.read_text("utf-8-sig"))


def point_ok(placement) -> bool:
    return isinstance(placement, dict) and isinstance(placement.get("position"), list) and len(placement["position"]) >= 3


def bg_name(bg: str) -> str:
    """Server rule: the bg path's directory name before /level/ ... 'ffxiv/wil_w1/twn/w1t1/level/w1t1' -> 'w1t1'."""
    return bg.split("/level/")[0].rsplit("/", 1)[-1] if "/level/" in bg else bg.rsplit("/", 1)[-1]


def main() -> int:
    chain = load(MSQ / "chain.json")
    tt = S.read(EXD, "TerritoryType", SCHEMA_TT)
    pn = S.read(EXD, "PlaceName", None, want={"Column0"})
    chain_bg = {t["territoryId"]: (t.get("bg"), t.get("intendedUse", -1)) for t in chain["uldahTerritoryOrder"]}

    served_ids, served_bgs = set(), set()
    for tid, bg in SERVED:
        if (CACHE / bg / "collision/collision.rcol").exists() and (CACHE / bg / "scene/markers.json").exists():
            served_ids.add(tid)
            served_bgs.add(bg)
    cache_dirs = sorted(p.name for p in CACHE.iterdir() if p.is_dir())

    def info(tid: int):
        row = tt.get(tid)
        if not row:
            return {"bg": None, "use": -1}
        return {"bg": bg_name(row["Bg"]) if row["Bg"] else None, "use": row["TerritoryIntendedUse"], "place": row["PlaceName"], "name": row["Name"]}

    def serve(tid: int, built_bgs: set[str]) -> bool:
        """StoryQuestHost.Serve against a set of built bgs (initially the served ones)."""
        if tid in served_ids:
            return True
        i = info(tid)
        return bool(i["bg"]) and i["use"] != QUEST_BATTLE_USE and i["bg"] in built_bgs

    def place_name(tid: int) -> str:
        i = info(tid)
        row = pn.get(i.get("place", 0))
        return (row or {}).get("Column0", "") or ""

    # Sanity: the chain's own bg table (what the server loads) agrees with TerritoryType on every territory it lists.
    disagree = [t for t, (bg, use) in chain_bg.items() if bg and (bg_name(bg) != info(t)["bg"] or use != info(t)["use"])]

    def baked(bg):
        return bool(bg) and (CACHE / bg / "collision/collision.rcol").exists() and (CACHE / bg / "scene/markers.json").exists()

    quests = {int(p.stem): load(p) for p in sorted((MSQ / "quests").glob("*.json"))}

    def analyse(q: dict) -> dict:
        """Server classification of the quest (all territories assumed unbuilt except the served set) plus the
        territory needs that baking must satisfy.  Returns territory ids, in the order the quest touches them."""
        need: list[int] = []      # open-map territory ids (any intended use but 9) in touch order
        inst: list[tuple[str, int]] = []  # (kind, territory id) of instance / quest-battle territories
        steps = []                # per step: dict(kind, special, eobj, levels[], targets)
        for todo in q["objectives"]["todos"]:
            kinds = {t["kind"] for t in todo["targets"]}
            steps.append({"kinds": kinds, "levels": todo["levelDetails"], "seq": todo["completesSeq"], "targets": todo["targets"],
                          "index": todo["index"]})
        issuer, target = q["issuer"].get("placement"), q["target"].get("placement")
        return {"issuer": issuer, "target": target, "steps": steps, "content": q["content"], "need": need, "inst": inst}

    def server_category(q: dict, a: dict, built_bgs: set[str]) -> str:
        """Mirror of StoryBook.Compile's first blocked reason, folded into the server check's categories.
        'kill-bound-unknown': a kill step on a built territory whose binding/field-spawn outcome needs enemy-bindings
        and the field spawn table (not reproduced here)."""
        issuer_ok = point_ok(a["issuer"]) and serve(a["issuer"]["territoryId"], built_bgs)
        if not issuer_ok:
            return "territory-not-built"
        steps = a["steps"]
        target_ok = point_ok(a["target"]) and serve(a["target"]["territoryId"], built_bgs)
        if not target_ok and all(s["seq"] != 255 for s in steps):
            return "other"
        unknown = False
        for s in steps:
            levels, kinds = s["levels"], s["kinds"]
            if "special" in kinds:
                return "special-step"  # instanced battle / instance / quest enemy group: never a territory category
            missing = next((l["territoryId"] for l in levels if not serve(l["territoryId"], built_bgs)), None)
            if "BNpcBase" in kinds:
                if "EObj" in kinds:
                    return "special-step"  # spawn-on-arrival / unbound quest enemies
                if missing is not None:
                    return "territory-not-built"
                unknown = True  # binding file + field spawns decide; treated as a non-territory blocker
                return "kill-bound-unknown"
            if missing is not None:
                return "territory-not-built"
            targets = [t for t in s["targets"] if t["kind"] in ("ENpcResident", "EObj", "Aetheryte")]
            if not targets and not levels:
                return "other"
            if targets:
                def has_where(t):
                    lv = [l for l in levels if l.get("object") == t["id"]]
                    pick = lv[0] if lv else (levels[0] if len(levels) == 1 else None)
                    return pick is not None and point_ok(pick) and serve(pick["territoryId"], built_bgs)
                if any(not has_where(t) for t in targets):
                    return "other"
        return "kill-bound-unknown" if unknown else "runnable"

    def needs(q: dict, a: dict) -> tuple[list[int], list[tuple[str, int]]]:
        """Territories the quest touches: issuer, then each non-special ToDo's Level rows (and the turn-in target when
        no ToDo completes it).  Instance territories (intended use 9, QuestBattle/InstanceContent) are returned apart."""
        order: list[int] = []
        inst: list[tuple[str, int]] = []
        def add(tid):
            if tid is None:
                return
            if info(tid)["use"] == QUEST_BATTLE_USE:
                if ("level-in-quest-battle-territory", tid) not in inst:
                    inst.append(("level-in-quest-battle-territory", tid))
            elif tid not in order:
                order.append(tid)
        if point_ok(a["issuer"]):
            add(a["issuer"]["territoryId"])
        for s in a["steps"]:
            if "special" in s["kinds"]:
                continue
            for l in s["levels"]:
                add(l["territoryId"])
        if point_ok(a["target"]) and all(s["seq"] != 255 for s in a["steps"]):
            add(a["target"]["territoryId"])
        has_special = any("special" in s["kinds"] for s in a["steps"])
        if has_special:
            for b in a["content"]["questBattles"]:
                for t in b["territoryIds"]:
                    if ("quest-battle", t) not in inst:
                        inst.append(("quest-battle", t))
            for c in a["content"]["instanceContent"]:
                if ("instance-content", c["territoryId"]) not in inst:
                    inst.append(("instance-content", c["territoryId"]))
        return order, inst

    analysed = {qid: analyse(q) for qid, q in quests.items()}
    for qid, q in quests.items():
        analysed[qid]["need"], analysed[qid]["inst"] = needs(q, analysed[qid])

    def route_for(route_key: str, start_class: int) -> list[int]:
        chain_route = ROUTES[route_key][0]
        ids = chain["routes"][chain_route]
        groups = chain["alternativeGroups"]
        group_of = {i: g for g, members in groups.items() for i in members}
        variant = {i: (quests[i]["requirements"].get("startClassVariant") or {}).get("classJobId") for i in quests}
        out = []
        for i in ids:
            g = group_of.get(i)
            if g is None or variant.get(i) is None:
                out.append(i)
                continue
            members = [m for m in groups[g] if m in quests]
            if any(variant[m] == start_class for m in members):
                if variant[i] == start_class:
                    out.append(i)
            elif members[0] == i:
                out.append(i)
        return out

    def unbuilt_of(qid: int, built: set[str]) -> list[str]:
        """Unbuilt bgs of the quest in touch order (a territory counts as built when served or its bg is baked)."""
        out: list[str] = []
        for t in analysed[qid]["need"]:
            if t in served_ids:
                continue
            bg = info(t)["bg"]
            if bg and bg not in built and bg not in out:
                out.append(bg)
            elif not bg and f"?t{t}" not in out:
                out.append(f"?t{t}")
        return out

    result_routes = {}
    check_lines = {}
    for key, (chain_route, start, label) in ROUTES.items():
        route = route_for(key, start)
        built = set(served_bgs)
        # --- server-classification reproduction (nothing baked beyond the served set)
        cats = collections.Counter(server_category(quests[i], analysed[i], built) for i in route)
        # --- greedy walk
        territories_by_bg: dict[str, set[int]] = collections.defaultdict(set)
        for i in route:
            for t in analysed[i]["need"]:
                if t not in served_ids and info(t)["bg"]:
                    territories_by_bg[info(t)["bg"]].add(t)
        inst_first: dict[tuple[str, int], dict] = {}
        inst_count = collections.Counter()
        for i in route:
            for kind, t in analysed[i]["inst"]:
                inst_count[(kind, t)] += 1
                inst_first.setdefault((kind, t), {"id": i, "name": quests[i]["name"], "order": quests[i]["order"]})
        needing = collections.Counter()
        for i in route:
            for bg in set(unbuilt_of(i, served_bgs)):
                needing[bg] += 1
        no_inst = [i for i in route if not analysed[i]["inst"] and not any(info(t)["use"] == QUEST_BATTLE_USE for t in analysed[i]["need"])]
        order = []
        cur = set(served_bgs)
        while True:
            first = next((i for i in route if unbuilt_of(i, cur)), None)
            if first is None:
                break
            bg = unbuilt_of(first, cur)[0]
            cur.add(bg)
            satisfied = [i for i in route if not unbuilt_of(i, cur)]
            prefix = next((n for n, i in enumerate(route) if unbuilt_of(i, cur)), len(route))
            tids = sorted(territories_by_bg.get(bg, set()))
            names = collections.Counter(place_name(t) for t in tids if place_name(t))
            order.append({
                "rank": len(order) + 1, "bg": bg, "territoryTypeIds": tids,
                "placeName": names.most_common(1)[0][0] if names else "",
                "firstBlockingQuest": {"id": first, "name": quests[first]["name"], "order": quests[first]["order"]},
                "questsUnblockedCumulative": len(satisfied),
                "questsUnblockedCumulativeNoInstanceNeeds": len(set(satisfied) & set(no_inst)),
                "chainPrefixUnblocked": prefix,
                "questsNeedingThisTerritory": needing[bg],
                "cacheDirectoryPresent": bg in cache_dirs, "collisionAndMarkersBaked": baked(bg),
            })
        instances = []
        for (kind, t), n in sorted(inst_count.items(), key=lambda kv: inst_first[kv[0]]["order"]):
            i = info(t)
            instances.append({"territoryTypeId": t, "kind": kind, "bg": i["bg"], "territoryName": i.get("name"), "placeName": place_name(t),
                              "intendedUse": i["use"], "firstQuest": inst_first[(kind, t)], "questsNeedingThisTerritory": n,
                              "cacheDirectoryPresent": bool(i["bg"]) and i["bg"] in cache_dirs, "collisionAndMarkersBaked": baked(i["bg"])})
        result_routes[key] = {
            "chainRoute": chain_route, "startClassJobId": start, "variantBasis": label, "routeQuests": len(route),
            "serverClassification": dict(sorted(cats.items())),
            "questsAlreadyUnblocked": sum(1 for i in route if not unbuilt_of(i, served_bgs)),
            "order": order, "instances": instances,
        }
        check_lines[key] = dict(cats)

    doc = {
        "schema": 1,
        "description": "Bake priority list. routes.<key>.order is the order in which unbuilt open-map territories (grouped by bg scene) first block "
                       "the chain: walk the route in chain order; the first quest touching a bg that is not built decides the next rank; that bg is then "
                       "assumed built and the walk continues. questsUnblockedCumulative = route quests whose open-map territory needs are all built after "
                       "ranks 1..n (instance/quest-battle territories and non-territory blockers such as kill bindings or unimplemented quest battles are "
                       "ignored); ...NoInstanceNeeds additionally excludes quests that touch an instance or quest-battle territory; chainPrefixUnblocked = how many "
                       "chain-order quests from the start have all territory needs met. Territory needs per quest = issuer placement, each non-special ToDo "
                       "Level row territory, and the turn-in target when no ToDo completes it. Instances (TerritoryIntendedUse 9 variants, QuestBattle and "
                       "InstanceContent territories) are listed per route in 'instances' and are never assumed bakeable as open maps.",
        "generated": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "method": "tools/story/build_territory_demand.py; classification mirrors StoryBook.Compile/Serve; territory->bg from the local TC TerritoryType sheet "
                  "(Bg directory name; chain.json uldahTerritoryOrder agrees on all its entries: disagreements=%d); built = the served packs of "
                  "data/territories/served-index.json (servedTerritoryIds below) when their collision+markers exist; variants by Quest.ClassJobUnlock (requirements.startClassVariant) of each "
                  "20:<city> alternative group, which does distinguish all start classes; the three Ul'dah/Limsa/Gridania chain routes are the only city "
                  "branches (Grand Company variants are shared alternatives of one order key and count as chain quests)." % len(disagree),
        "servedTerritoryIds": sorted(served_ids),
        "servedBgs": sorted(served_bgs),
        "builtBgs": cache_dirs,
        "routes": result_routes,
    }
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote", OUT)
    for k, v in check_lines.items():
        print(k, v)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
