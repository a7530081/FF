"""Build the local TC field model supplement, reviewed pairs and exact action kits.

Run with Python -I -S -B, optionally adding --check for a read-only comparison.
The groups are observed candidates. Terrain, spawn policy and quest credit stay
with the host. This tool never reads character state or changes the base table.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/original-client"
EXD = ROOT.parent / "素材提取/named_tables/exd"
SCHEMAS = ROOT / "tools/territory/npcs/schemas_expanded"
OUTPUT = DATA / "ambient-expansion.json"
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "tools/story"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _msq_schema as tc
from ambient_actions import build as observed_actions

# These are field territories only. The SB plain JSONs contain no ambient
# groups. DT observations have their own table, distinct from candidateClusters.
# Source pattern, territories, group key, minimum level, expected groups/points.
FIELDS = (
    ("e27-xter-hw/spawns/{}.json", range(397, 403), "ambient", 50, 179, 3307),
    ("spawns-sb/{}.ambient.json", (612, 613, 614, 620, 621, 622), "ambient", 60, 138, 1890),
    ("spawns-shb/{}.json", range(813, 819), "ambient", 70, 146, 3128),
    ("ew-territories/spawns-ew/{}.json", range(956, 962), "ambient", 80, 96, 703),
    ("spawns-dt/{}.json", range(1187, 1193), "observedAnchors", 90, 125, 1686),
)
SLOTS = "Head Body Hands Legs Feet Ears Neck Wrists RightRing LeftRing".split()


def require(ok, why):
    if not ok:
        raise ValueError(why)


def load(path):
    return json.loads(path.read_bytes())


def check_headers():
    layouts = load(ROOT / "tools/story/tc-layout.json")["sheets"]
    headers = {key: layouts[key]["headerSha256"] for key in ("BNpcBase", "BNpcName", "ModelChara")}
    headers.update(
        NpcEquip="08c58d96245f797fe2aef553a9612db8413df912faf6eda8494636f21bc0fe53",
        BNpcCustomize="a1778117e724f1062d5752987a51dc71a079d79c13d062f389c266551a6dfabf",
    )
    for sheet, expected in headers.items():
        require(hashlib.sha256((EXD / f"{sheet}.exh").read_bytes()).hexdigest() == expected,
                f"TC layout changed: {sheet}")


def named(sheet, ids):
    # Expanded schemas contain just the list under fields. Pair names with
    # columns in physical order, retaining the original EXH column IDs.
    text = (SCHEMAS / f"{sheet}.yml").read_text("utf-8-sig")
    names = tc.flatten(tc.parse_fields("fields:\n" + text))
    cols = tc.named_columns(EXD, sheet, None)[1]
    require(len(names) == len(cols), f"schema mismatch: {sheet}")
    mapping = [(key, col[0]) for key, col in zip(names, cols)]
    return {i: {key: row[c] for key, c in mapping}
            for i, row in tc.read(EXD, sheet, rows=ids).items()}


def appearances(bases):
    # _msq_schema uses EXH indices. BNpcBase columns 4/5/6/7 are scale,
    # model, customization and equipment. Reproduce gen_bnpc_models.py's
    # equipment masks, dye offsets and ring order for the complete old table.
    models = named("ModelChara", {v["Column5"] for v in bases.values()})
    gear = named("NpcEquip", {v["Column7"] for v in bases.values() if v["Column7"]})
    looks = tc.read(EXD, "BNpcCustomize", rows={v["Column6"] for v in bases.values() if v["Column6"]})
    result = {}
    for base, row in bases.items():
        model, equip, custom = row["Column5"], row["Column7"], row["Column6"]
        entry = dict(modelChara=model, scale=row["Column4"], modelType=models[model]["Type"])
        if equip:
            e = gear[equip]
            entry.update(npcEquip=equip,
                         main=e["ModelMainHand"] | (e["DyeMainHand"] << 48),
                         off=e["ModelOffHand"] | (e["DyeOffHand"] << 48),
                         gear=[(e["Model" + s] & 0xFFFFFF) | (e["Dye" + s] << 24) for s in SLOTS])
        if custom:
            entry.update(bnpcCustomize=custom, customize26=[looks[custom][f"Column{n}"] for n in range(26)])
        result[base] = entry
    return result

def observations():
    groups, seen = {}, set()
    for pattern, territories, key, _, _, _ in FIELDS:
        for zone in territories:
            source = load(DATA / pattern.format(zone))
            require(source["schemaVersion"] == 1 and source["territory"]["territoryType"] == zone,
                    f"wrong field {zone}")
            rows = groups[zone] = {}
            for group in source[key]:
                base = group["bnpcBase"]["value"]
                name = group["bnpcName"]["id"]["value"]
                label = group["bnpcName"]["tcName"]["value"]
                kind = "observed" if key == "observedAnchors" else "ambient"
                points = group["points"]
                require(type(base) is int and base > 0 and type(name) is int and name > 0
                        and group["groupKey"] == f"{zone}.{kind}.{name}.{base}"
                        and group["bnpcBase"]["tier"] == "observation_cluster"
                        and group["bnpcName"]["tcName"]["tier"] == "client_sheet" and label
                        and (base, name) not in rows and len(points) == group["count"] > 0,
                        f"invalid group {zone}/{base}/{name}")
                for point in points:
                    instance, pos = point["instanceId"], point["position"]
                    require(type(instance) is int and 0 < instance < 2**63 and instance not in seen
                            and type(point["level"]) is int and len(pos) == 3 and all(map(math.isfinite, pos)),
                            f"invalid point {zone}/{instance}")
                    seen.add(instance)
                rows[base, name] = label, [p["level"] for p in points]
    return groups


def field_rules(zones, models):
    # All expansion files contain passive placeholders. Estimate a sense only
    # from high-level ordinary open-world data, never duties, quests or FATE.
    # Same model family with a consistent non-visual sense wins. Other families
    # use the most common active sense and range of the reference population.
    from collections import Counter, defaultdict
    families = named("ModelChara", {v["modelChara"] for v in models.values()})
    def family(base):
        row = families[models[base]["modelChara"]]
        return row["Type"], row["Model"]

    votes = defaultdict(set)
    active = Counter()
    for path in sorted((DATA / "spawns").glob("*.json")):
        if not path.stem.isdecimal():
            continue
        for group in load(path).get("ambient", ()):
            base = group["bnpcBase"]["value"]
            if base not in models or models[base]["modelType"] != 3:
                continue
            for point in group["points"]:
                if point["level"] < 40:
                    continue
                raw = point["aggroRaw"]
                first = next(((k, r) for k, r in zip(raw["sense"], raw["senseRange"])
                              if k in (1, 2) and r > 0), None)
                if raw["activeType"] == 1:
                    votes[family(base)].add(0)
                elif first:
                    votes[family(base)].add(first[0])
                    active[first] += 1
    require(active.most_common(1)[0][0] == (1, 14) and active[2, 10] > 0,
            "review reference senses before regenerating")
    wanted = sorted({b for rows in zones.values() for b, _ in rows})
    return {"passive": [b for b in wanted if votes[family(b)] == {0}],
            "hearing": [b for b in wanted if votes[family(b)] == {2}]}


def build():
    check_headers()
    groups = observations()
    old = load(DATA / "bnpc-models.json")["bases"]
    pairs = {p for zone in groups.values() for p in zone}
    wanted = {int(k) for k in old} | {base for base, _ in pairs}
    bases = tc.read(EXD, "BNpcBase", rows=wanted)
    names = tc.read(EXD, "BNpcName", rows={n for _, n in pairs}, want={"Column0"})
    require(set(bases) == wanted and len(old) == 1647, "missing bases or unexpected model baseline")
    models = appearances(bases)
    for key, value in old.items():
        require(models[int(key)] == value, f"existing model differs: {key}")

    zones, added = {}, set()
    for pattern, territories, _, low, expected, points in FIELDS:
        total = count = 0
        for zone in territories:
            selected = zones[str(zone)] = []
            for (base, name), (label, levels) in sorted(groups[zone].items()):
                require(names[name]["Column0"] == label, f"TC name mismatch: {zone}/{base}/{name}")
                row, model = bases[base], models[base]
                # Conservative observation filter, not an official spawn rule.
                # Keep the common field profile, rank zero and at least three
                # positions. The level-70 pool in 613 includes tower encounters.
                if ((row["Column1"], row["Column3"], row["Column12"]) != (4, 0, 0)
                        or model["modelType"] not in (1, 2, 3) or len(levels) < 3
                        or min(levels) < low or max(levels) > (69 if zone == 613 else low + 10)):
                    continue
                require(0 < model["scale"] <= 10
                        and (model["modelChara"] or "customize26" in model)
                        and (model["modelType"] == 3 or "gear" in model),
                        f"incomplete model: {base}")
                selected.append([base, name])
                if str(base) not in old:
                    added.add(base)
                total += 1
                count += len(levels)
            require(selected, f"empty field {zone}")
        require((total, count) == (expected, points), f"changed observation counts: {pattern}")
    require(len(added) == 616 and len(zones) == 30 and [4803, 3471] in zones["397"],
            "unexpected field model coverage")
    sources = {str(z): hashlib.sha256((DATA / pattern.format(z)).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
               for pattern, ids, *_ in FIELDS for z in ids}
    actions = observed_actions(zones, groups)
    require((len(actions), sum(len(group["actions"]) for group in actions)) == (18, 27),
            "review changed TC/R10 field action coverage")
    return {"version": 1, "models": {str(i): models[i] for i in sorted(added)}, "zones": zones,
            "sources": sources, "senses": field_rules(zones, models), "actions": actions}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare bytes without writing")
    args = parser.parse_args()
    result = build()
    data = (json.dumps(result, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n").encode("utf-8")
    require(OUTPUT.resolve() == OUTPUT, "unexpected output link")
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_bytes() != data:
            raise SystemExit("ambient-expansion.json is missing or differs from local TC data")
    elif not OUTPUT.exists() or OUTPUT.read_bytes() != data:
        OUTPUT.write_bytes(data)
    print(f"{len(result['zones'])} fields, {sum(map(len, result['zones'].values()))} groups, "
          f"{len(result['models'])} new models, {len(result['actions'])} action kits, "
          f"sha256={hashlib.sha256(data).hexdigest()}")


if __name__ == "__main__":
    main()
