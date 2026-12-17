"""Compare ambient spawn inputs against the same-level rank-one baseline.
Default v5, placement scale 1. Not a list of live or reachable monsters."""
import argparse
import math
import json
from collections import Counter
from check_mob_coverage import DATA, read, audit
from duty_hp_model import eligible, unheld_rows, variant_inputs
import duty_hp_cohorts


def strength(level, row, observed, placed):
    rank = 1 if not observed else min((1, 2, 5, 9), key=lambda r: abs(math.log(observed / row["baseObserved"] / r)))
    baseline = round(row["maxHp"] / 10) * 10
    hp = placed if placed > 0 else round(row["maxHp"] * rank / 10) * 10
    d = round(12 + 6.625 * (max(1, level) - 1))
    return dict(hp=hp, baseline=baseline, source="layout" if placed > 0 else f"rank{rank}",
                defaultStrike=round(min(.6 * d, .04 * max(1000, 10 * d))))


ARR = (1, 2, 3, 4, 6, 8, 11, 15, 16, 27, 32, 56, 57, 58, 59, 60, 61, 66, 72, 77, 79, 84, 830)
ENCOUNTERS = DATA / "spawns/encounters"
KINDS = ("layout", "observed-rank", "reference", "historical", "estimate", "cohort", "field")


PROFILE_ERRORS = (OSError, ValueError, TypeError, AttributeError, KeyError, OverflowError)


def _add_candidates(profile, territory, key, indexed):
    """Return a new index only after all candidates for this source and zone pass."""
    result, seen = dict(indexed), set()
    for r in unheld_rows(profile, key, territory):
        i = r["instance"]
        if i in indexed and indexed[i][2] == "reference":
            continue
        identity = (r["base"], r["name"], r["level"])
        if (i in seen or i in indexed or
                any(type(v) is not int or not 0 < v < 2**31 for v in (*identity, r["hp"]))):
            raise ValueError("bad or duplicate identity")
        seen.add(i)
        value = r["hp"]
        if key == "modelRows":
            if not eligible(profile, r):
                continue
        elif key == "variantRows":
            dataset = read(ENCOUNTERS / f"{territory}.json")
            layout = read(ENCOUNTERS / f"{territory}.hp.json")
            value = variant_inputs(r, dataset, layout)
        elif not r["source"].strip() or not profile["sources"][r["source"]]["basis"].strip():
            raise ValueError("bad source")
        result[i] = (identity, value, "reference" if key == "rows" else "estimate")
    return result


def candidates(profile, territory, estimates, *, historical=False, warnings=None):
    """Strict by default. Reports can collect issues and keep independent valid sources."""
    if profile["schema"] != "duty-hp-reference-v1" or "sources" not in profile:
        raise ValueError("missing schema or sources")
    indexed = _add_candidates(profile, territory, "rows", {})
    for enabled, key in ((estimates, "modelRows"), (estimates, "variantRows"),
                         (historical, "historicalRows"), (estimates, "cohorts")):
        if not enabled:
            continue
        try:
            if key == "cohorts":
                indexed = duty_hp_cohorts.apply(profile, ENCOUNTERS, territory, indexed)
            elif key == "historicalRows":
                indexed = historic_candidates(profile, territory, indexed)
            else:
                indexed = _add_candidates(profile, territory, key, indexed)
        except PROFILE_ERRORS as error:
            if warnings is None:
                raise
            warnings.append(f"{key}: {error}")
    return indexed


def historic_candidates(profile, territory, indexed):
    """Pre-6.1 stress test. Validate one unambiguous old body per name."""
    selected = unheld_rows(profile, "historicalRows", territory)
    if not selected:
        return indexed
    doc = read(ENCOUNTERS / f"{territory}.json")
    results, seen = dict(indexed), set()
    for r in selected:
        src = profile["historicalSources"][r["source"]]
        cfc = src["cfc"]
        if type(cfc) is not int or cfc <= 0:
            raise ValueError("invalid historical duty")
        duty = read(DATA / "duties" / f"cfc-{cfc}.json")["duty"]
        point = r["instance"]
        if (point in seen or not src["basis"].strip() or not src["url"].startswith("https://") or
                r["role"] not in ("mid", "final") or
                any(type(r[k]) is not int or not 0 < r[k] < 2**31 for k in ("base","name","level","instance","hp")) or
                (cfc, territory, doc["territory"]["bg"], 4, 1, "dungeon", r["level"], src["sync"]) !=
                tuple(duty[k] for k in ("cfc","territoryType","bg","totalPlayers","parties","dutyClass","levelRequired","levelSync"))):
            raise ValueError("bad historical identity")
        bodies = [(p["instanceId"], p["level"], g["bnpcBase"]["value"]) for g in doc["ambient"]
                  if g["bnpcName"]["id"]["value"]==r["name"] for p in g["points"]]
        if bodies != [(point, r["level"], r["base"])]:
            raise ValueError("ambiguous old body")
        seen.add(point)
        if point not in results or results[point][2] == "estimate":
            results[point] = ((r["base"],r["name"],r["level"]), r["hp"], "historical")
    return results


def resolve(level, row, observed, placed, candidate, base, name):
    value = strength(level, row, observed, placed)
    kind = "layout" if placed > 0 else "observed-rank" if observed else "field"
    if kind == "field" and candidate and candidate[0] == (base, name, level):
        value["hp"], kind = candidate[1:]
    value["source"] = kind
    return value


def compare(reference=False, estimates=False, duties=False, historical=False):
    detailed = reference or estimates or duties or historical
    coverage = {} if duties else audit()
    definitions, missing = {}, {}
    if detailed:
        for cfc in ARR:
            path = DATA / "duties" / f"cfc-{cfc}.json"
            if not path.is_file():
                missing[cfc] = "definition"
                continue
            d = read(path)["duty"]
            t = d["territoryType"]
            if d["cfc"] != cfc or t in definitions:
                raise ValueError(path)
            definitions[t] = d
            if not (ENCOUNTERS / f"{t}.json").is_file():
                missing[cfc] = "encounter"
            elif duties:
                coverage[f"encounters/{t}.json"] = {}
    profile_path = ENCOUNTERS / "duty-hp-reference.json"
    profile, issues = None, {}
    if reference and profile_path.is_file():
        try:
            profile = read(profile_path)
        except (OSError, ValueError) as error:
            issues[profile_path.name] = str(error)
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
        indexed, matched = {}, set()
        territory = doc["territory"]["territoryType"]
        if detailed and p.parent == ENCOUNTERS and territory in definitions:
            if p.stem != str(territory) or doc["territory"]["bg"] != definitions[territory]["bg"]:
                raise ValueError(f"territory mismatch {key}")
            if profile is not None:
                warnings = []
                try:
                    indexed = candidates(profile, territory, estimates, historical=historical, warnings=warnings)
                except PROFILE_ERRORS as error:
                    warnings.append(f"reference: {error}")
                if warnings:
                    issues[key] = " / ".join(warnings)
        counts, sources, examples = Counter(), Counter(), {}
        aggro, ranges = Counter(), Counter()
        for group in doc["ambient"]:
            samples = group.get("hp", {}).get("value")
            seen = {s["level"]: s["maxMaxHp"] for s in (samples if isinstance(samples, list) else [])
                    if len(s["distinctMaxHp"]) == 1 and s["maxMaxHp"] > 0}
            for point in group["points"]:
                lv, ident = point["level"], str(point["instanceId"])
                args = (lv, rows[max(1, min(lv, len(rows))) - 1], seen.get(lv), explicit.get(ident, 0))
                if detailed:
                    site = point["instanceId"]
                    value = resolve(*args, indexed.get(site), group["bnpcBase"]["value"], group["bnpcName"]["id"]["value"])
                    if value["source"] in ("reference", "historical", "estimate", "cohort"):
                        matched.add(site)
                else:
                    value = strength(*args)
                hp, base = value["hp"], value["baseline"]
                counts["above" if hp > base else "equal" if hp == base else "below"] += 1
                sources[value["source"]] += 1
                if duties:
                    continue
                raw = point["aggroRaw"]
                first = next((s for s in raw["sense"] if s in (1, 2)), 0)
                kind = "passive" if raw["activeType"] == 1 or not first else ("vision" if first == 1 else "hearing")
                aggro[kind] += 1
                if kind != "passive":
                    radius = next((r for s, r in zip(raw["sense"], raw["senseRange"]) if s == first), 0)
                    ranges[f"{kind}:{radius:g}"] += 1
                if lv in (15, 44) or ident in ("4246177", "4246419", "4035011", "3978771"):
                    k = f"{lv}-{value['source']}"
                    if ident in ("4246177", "4246419", "4035011", "3978771"):
                        k = ident
                    examples.setdefault(k, dict(level=lv, id=ident, name=group["bnpcName"]["tcName"]["value"], **value))
        if duties:
            zones[key] = dict(cfc=definitions[territory]["cfc"], territory=territory,
                              placements=sum(counts.values()), hp=counts, sources={k: sources[k] for k in KINDS},
                              covered=sum(counts.values()) - sources["field"], fallback=sources["field"],
                              unmatched=sorted(indexed.keys() - matched))
            continue
        if sum(counts.values()) != cov["placements"]:
            raise ValueError(key)
        zones[key] = dict(hp=counts, aggro=aggro, ranges=ranges, sources=sources, skills=cov["skills"], samples=examples)
    options = dict(reference=reference, estimates=reference and estimates, historical=reference and historical,
                   profileMissing=reference and not profile_path.is_file(), issues=issues,
                   scope="Static ambient inputs, scale 1. No floor checks, reachability or live settings.")
    if duties:
        totals = {k: sum(z[k] for z in zones.values()) for k in ("placements", "covered", "fallback")}
        totals["unmatched"] = sum(len(z["unmatched"]) for z in zones.values())
        totals["sources"] = {k: sum(z["sources"][k] for z in zones.values()) for k in KINDS}
        totals["hp"] = sum((z["hp"] for z in zones.values()), Counter())
        return dict(options=options, files=len(zones), expected=len(ARR), missing=missing, zones=zones, summary=totals)
    summary = {}
    for subset in ("field", "encounters"):
        group = [v for k, v in zones.items() if k.startswith("encounters/") == (subset == "encounters")]
        summary[subset] = dict(files=len(group), **{k: sum((v[k] for v in group), Counter()) for k in ("hp", "sources", "skills", "aggro", "ranges")})
    return dict(summary=summary, zones=zones, **({"options": options} if detailed else {}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", action="store_true", help="simulate OF_DUTY_HP_REFERENCE=1")
    parser.add_argument("--estimates", action="store_true", help="simulate OF_DUTY_HP_ESTIMATES=1 (requires --reference)")
    parser.add_argument("--historical", action="store_true", help="simulate OF_DUTY_HP_HISTORICAL=1 (requires --reference)")
    parser.add_argument("--duties", action="store_true", help="only ARR duty inputs and missing files")
    print(json.dumps(compare(**vars(parser.parse_args())), ensure_ascii=False, sort_keys=True, indent=2))
