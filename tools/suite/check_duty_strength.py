"""Compare ambient spawn inputs against the same-level rank-one baseline.
Default v5, placement scale 1. Not a list of live or reachable monsters."""
import math
import json
from collections import Counter
from check_mob_coverage import DATA, read, audit


def strength(level, row, observed, placed):
    rank = 1 if not observed else min((1, 2, 5, 9), key=lambda r: abs(math.log(observed / row["baseObserved"] / r)))
    baseline = round(row["maxHp"] / 10) * 10
    hp = placed if placed > 0 else round(row["maxHp"] * rank / 10) * 10
    d = round(12 + 6.625 * (max(1, level) - 1))
    return dict(hp=hp, baseline=baseline, source="layout" if placed > 0 else f"rank{rank}",
                defaultStrike=round(min(.6 * d, .04 * max(1000, 10 * d))))


def compare():
    coverage = audit()
    table = read(DATA / "monster-hp-v3.json")
    if table["rule"] != "original-front-monster-hp-v5":
        raise ValueError("review active HP rule")
    rows = table["maxHpByLevel"]
    zones = {}
    for key, cov in coverage.items():
        p = DATA / "spawns" / key
        doc = read(p)
        layout = p.with_suffix(".hp.json")
        explicit = read(layout)["hp"] if layout.is_file() else {}
        counts, sources, examples = Counter(), Counter(), {}
        aggro, ranges = Counter(), Counter()
        for group in doc["ambient"]:
            samples = group.get("hp", {}).get("value")
            seen = {s["level"]: s["maxMaxHp"] for s in (samples if isinstance(samples, list) else [])
                    if len(s["distinctMaxHp"]) == 1 and s["maxMaxHp"] > 0}
            for point in group["points"]:
                lv, ident = point["level"], str(point["instanceId"])
                value = strength(lv, rows[max(1, min(lv, len(rows))) - 1], seen.get(lv), explicit.get(ident, 0))
                raw = point["aggroRaw"]
                first = next((s for s in raw["sense"] if s in (1, 2)), 0)
                kind = "passive" if raw["activeType"] == 1 or not first else ("vision" if first == 1 else "hearing")
                aggro[kind] += 1
                if kind != "passive":
                    radius = next((r for s, r in zip(raw["sense"], raw["senseRange"]) if s == first), 0)
                    ranges[f"{kind}:{radius:g}"] += 1
                hp, base = value["hp"], value["baseline"]
                counts["above" if hp > base else "equal" if hp == base else "below"] += 1
                sources[value["source"]] += 1
                if lv in (15, 44) or ident in ("4246177", "4246419", "4035011", "3978771"):
                    k = f"{lv}-{value['source']}"
                    if ident in ("4246177", "4246419", "4035011", "3978771"):
                        k = ident
                    examples.setdefault(k, dict(level=lv, id=ident, name=group["bnpcName"]["tcName"]["value"], **value))
        if sum(counts.values()) != cov["placements"]:
            raise ValueError(key)
        zones[key] = dict(hp=counts, aggro=aggro, ranges=ranges, sources=sources, skills=cov["skills"], samples=examples)
    summary = {}
    for subset in ("field", "encounters"):
        group = [v for k, v in zones.items() if k.startswith("encounters/") == (subset == "encounters")]
        summary[subset] = dict(files=len(group), **{k: sum((v[k] for v in group), Counter()) for k in ("hp", "sources", "skills", "aggro", "ranges")})
    return dict(summary=summary, zones=zones)


if __name__ == "__main__":
    print(json.dumps(compare(), ensure_ascii=False, sort_keys=True, indent=2))
