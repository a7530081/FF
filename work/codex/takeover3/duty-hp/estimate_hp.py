"""Offline four-member duty HP diagnostics. Run python -B estimate_hp.py [--json].

The fold unit is a whole duty. Each role/name/level has one vote within that duty,
and each training duty contributes one median ratio. Errors are macro-averaged
by duty. Edge folds are reported as stress tests, never as usable estimates.
No candidate is registered, persisted or fed back into the reference table.
"""
import argparse
import json
import math
from collections import defaultdict
from dataclasses import dataclass, replace
from statistics import fmean, median

from check_references import DATA, PROFILE, SPAWNS, read, verify


ROLES = ("normal", "add", "mid", "final", "trial")
MODELS = {
    "field": lambda x: x.field,  # unrounded maxHpByLevel.maxHp
    "level2": lambda x: x.level ** 2,
    "sync_g": lambda x: x.sync * x.g,
    "level_g": lambda x: x.level * x.g,
}
# Only unambiguous, single-position dungeon finals. Confirm against both files.
TARGETS = {1039: (3446839, 259, 444, 24), 1040: (3632938, 255, 422, 28)}
LIMITS = ("Offline community and historical references, not measured TW HP. "
          "Roles are inferred. Only four-member, single-party duties below level 50. "
          "No phase, prop or difficulty transfer. Comparing formulas on small samples "
          "is exploratory and gives no out-of-sample guarantee.")


@dataclass(frozen=True)
class Actor:
    zone: int
    site: int
    name: int
    level: int
    sync: int
    role: str
    field: int
    g: float
    hp: int | None = None
    source: str = ""
    base: int = 0


def sastasha_role(name, base):
    if name == 1206:
        return "final"
    if name in (1204, 1382):
        return "mid"
    if (name, base) in ((1205, 414), (1205, 415), (1207, 418)):
        return "add"
    if name in (1208, 1209) or (name, base) == (342, 412):
        return "special"
    if name in (1211, 1205, 1212, 1210, 342, 344, 346, 348, 38):
        return "normal"
    raise ValueError(f"unreviewed 1036 role: {name}/{base}")


def light_duties(docs):
    duties, contents, conditions = {}, set(), set()
    for doc in docs:
        d = doc["duty"]
        if ((d["totalPlayers"], d["parties"]) != (4, 1)
                or not 0 < d["levelRequired"] <= d["levelSync"] < 50):
            continue
        zone, content, cfc = d["territoryType"], d["instanceContentRow"], d["cfc"]
        if zone in duties or content in contents or cfc in conditions:
            raise ValueError("duplicate territory, instance content or duty")
        duties[zone] = doc
        contents.add(content)
        conditions.add(cfc)
    return duties


def load(profile=None):
    profile = read(PROFILE) if profile is None else profile
    verify(profile)
    duties = light_duties(read(p) for p in sorted((DATA / "duties").glob("cfc-*.json")))
    table = read(DATA / "monster-hp-v3.json")
    if table["rule"] != "original-front-monster-hp-v5":
        raise ValueError("review field HP table")
    levels = {r["level"]: r for r in table["maxHpByLevel"]}

    def actor(t, i, n, level, role, hp=None, base=0):
        d = duties[t]["duty"]
        if (role == "trial") != (d["dutyClass"] == "trial"):
            raise ValueError(f"wrong duty class for {t}/{i}")
        return Actor(t, i, n, level, d["levelSync"], role,
                     levels[level]["maxHp"], levels[level]["g"], hp, base=base)

    samples, targets, excluded = [], [], []
    for r in profile["rows"]:
        t, i = r["territory"], r["instance"]
        if t not in duties or r["role"] == "special" or "phase" in r or r.get("estimated"):
            excluded.append((t, i))
            continue
        samples.append(actor(t, i, r["name"], r["level"], r["role"], r["hp"], r["base"]))

    fixed = read(SPAWNS / "1036.hp.json")
    if fixed["territory"] != 1036:
        raise ValueError("wrong layout table")
    for t in (1036, *TARGETS):
        doc = read(SPAWNS / f"{t}.json")
        if (doc["territory"]["territoryType"], doc["territory"]["bg"]) != (t, duties[t]["duty"]["bg"]):
            raise ValueError(f"wrong map {t}")
        points = [(p["instanceId"], g["bnpcBase"]["value"], g["bnpcName"]["id"]["value"], p["level"])
                  for g in doc["ambient"] for p in g["points"]]
        if t == 1036:
            values = dict(fixed["hp"])
            for i, base, n, level in points:
                if str(i) not in values:
                    continue
                hp = values.pop(str(i))
                role = sastasha_role(n, base)
                if role == "special":
                    excluded.append((t, i))
                else:
                    samples.append(actor(t, i, n, level, role, hp, base))
            if values:
                raise ValueError("unmatched 1036 references")
        else:
            site, base, name, level = TARGETS[t]
            finals = [b["bnpcNameId"] for b in duties[t]["bosses"] if b["role"] == "final"]
            if finals != [name] or [p for p in points if p[2] == name] != [TARGETS[t]]:
                raise ValueError(f"ambiguous or changed final in {t}")
            target = actor(t, site, name, level, "final", base=base)
            if (t, site) in excluded or (SPAWNS / f"{t}.hp.json").is_file():
                raise ValueError(f"review alternate evidence for {t}/{site}")
            targets.append(target)
    sources = {(row["territory"], row["instance"]): row["source"] for row in profile["rows"]}
    return [replace(x, source="1036.hp" if x.zone == 1036 else sources[x.zone, x.site])
            for x in samples], targets, excluded


def group_samples(samples):
    """Return one observation per identity. Conflicting HPs stay out of training."""
    placements, by_key, mixed = set(), defaultdict(list), []
    for row in samples:
        if row.role == "special":
            continue
        if row.role not in ROLES or not 0 < row.level <= row.sync < 50:
            raise ValueError("unsupported role or level")
        if (row.zone, row.site) in placements:
            raise ValueError("duplicate reference placement")
        if type(row.hp) is not int or row.hp <= 0 or row.field <= 0 or not math.isfinite(row.g) or row.g <= 0:
            raise ValueError("invalid HP or growth")
        placements.add((row.zone, row.site))
        by_key[row.role, row.zone, row.name, row.level].append(row)
    groups = {role: defaultdict(list) for role in ROLES}
    for key, rows in sorted(by_key.items()):
        role, zone, _, _ = key
        if len({(x.field, x.g, x.sync) for x in rows}) != 1:
            raise ValueError("conflicting predictors")
        values = sorted({x.hp for x in rows})
        if len(values) > 1:
            mixed.append({"key": key, "hp": values})
        else:
            groups[role][zone].append(rows[0])
    for role in ("final", "trial"):
        if any(len(rows) > 1 for rows in groups[role].values()):
            raise ValueError("multiple distinct finals or phases in a duty")
    return groups, mixed


def fit(by_zone, scale, held_out):
    train = {t: rows for t, rows in by_zone.items() if t != held_out}
    if not train:
        return None
    ratios = [median(x.hp / scale(x) for x in rows) for rows in train.values()]
    levels = [x.level for rows in train.values() for x in rows]
    return median(ratios), min(levels), max(levels)


def within_span(x, low, high, syncs):
    return low <= x.level <= high and min(syncs) <= x.sync <= max(syncs)


def cross_validate(by_zone, scale, sources=None):
    """Optional source stress test discards entire duties sharing a held source."""
    skipped = []
    folds, errors, interpolation = [], [], []
    for t, held in sorted(by_zone.items()):
        blocked = {t}
        if sources is not None:
            if not sources[t]:
                skipped.append(t)
                continue
            blocked.update(z for z in by_zone if not sources[z] or sources[t] & sources[z])
        training = {z: rows for z, rows in by_zone.items() if z not in blocked}
        model = fit(training, scale, t)
        if model is None:
            skipped.append(t)
            continue
        syncs = [x.sync for rows in training.values() for x in rows]
        factor, low, high = model
        cases = []
        for x in held:
            pred = round(factor * scale(x))
            ape = 100 * abs(pred - x.hp) / x.hp
            cases.append(dict(name=x.name, level=x.level, observed=x.hp, predicted=pred,
                              ape_pct=ape, in_range=within_span(x, low, high, syncs)))
        loss = fmean(c["ape_pct"] for c in cases)
        errors.append(loss)
        if all(c["in_range"] for c in cases):
            interpolation.append(loss)
        folds.append(dict(held_out=t, training_levels=[low, high],
                          training_sync=[min(syncs), max(syncs)], excluded_duties=sorted(blocked),
                          cases=cases, mape_pct=loss))
    return dict(folds=folds, skipped_duties=skipped, macro_mape_pct=fmean(errors) if errors else None,
                worst_duty_mape_pct=max(errors, default=None),
                worst_actor_ape_pct=max((c["ape_pct"] for f in folds for c in f["cases"]), default=None),
                interpolation_duties=len(interpolation),
                interpolation_mape_pct=fmean(interpolation) if interpolation else None)


def predict(by_zone, x):
    """No prediction across categories, past the reference span or over a known final."""
    if x.role != "final" or x.hp is not None or not 0 < x.level <= x.sync < 50:
        raise ValueError("only unmapped low-level dungeon finals are eligible")
    if x.zone in by_zone or any(r.role != x.role for rows in by_zone.values() for r in rows):
        raise ValueError("target leakage or role mismatch")
    if len(by_zone) < 2:
        return {"status": "insufficient_duties"}
    estimates = {}
    syncs = [y.sync for rows in by_zone.values() for y in rows]
    for name, scale in MODELS.items():
        factor, low, high = fit(by_zone, scale, x.zone)
        if not within_span(x, low, high, syncs):
            return {"status": "outside_training_levels"}
        estimates[name] = round(factor * scale(x))
    return dict(status="exploratory_only", hp=estimates, training_duties=sorted(by_zone))


def analyse(samples, targets=(), excluded=()):
    samples, targets, excluded = list(samples), list(targets), list(excluded)
    report = baseline(samples, targets, excluded)
    # Secondary community figure in sources.dragons.basis. Do not add a vote.
    alternate = [replace(x, hp=51436) if (x.zone, x.site, x.name, x.level, x.role, x.hp, x.source)
                 == (1042, 4001014, 1680, 41, "final", 47684, "dragons") else x for x in samples]
    if alternate != samples:
        alt = baseline(alternate, targets, excluded)
        report["sensitivity_1042"] = dict(original_hp=47684, alternate_hp=51436,
                                          final=alt["buckets"]["final"], targets=alt["targets"])
    return report


def baseline(samples, targets, excluded):
    groups, mixed = group_samples(samples)
    # Use all sources per duty before identity deduplication, even across roles.
    sources = defaultdict(set)
    for x in samples:
        if x.source:
            sources[x.zone].add(x.source)
    buckets = {}
    for role, by_zone in groups.items():
        buckets[role] = dict(duties=len(by_zone), identities=sum(map(len, by_zone.values())),
                             source_models={k: cross_validate(by_zone, f, sources) for k, f in MODELS.items()},
                             models={k: cross_validate(by_zone, f) for k, f in MODELS.items()})
    known = {x.zone for x in samples if x.role == "final"}
    return dict(limits=LIMITS, placements=len(samples) + len(excluded), excluded=excluded, mixed=mixed, buckets=buckets,
                targets=[dict(territory=x.zone, level=x.level, name=x.name, site=x.site,
                              **({"status": "known_or_ambiguous_final"} if x.zone in known else
                                 predict(groups["final"], x))) for x in targets])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="Include individual holdout predictions.")
    args = parser.parse_args()
    report = analyse(*load())
    if args.json:
        print(json.dumps(report, indent=2, allow_nan=False))
        return
    print(LIMITS)
    print("Input placements:", report["placements"], "excluded separately:", len(report["excluded"]),
          "conflicting identities skipped:", report["mixed"])
    print("role duties names model mean% worst-duty% worst-actor% holdout-territory:error% (* edge)")
    for role, bucket in report["buckets"].items():
        for name, result in bucket["models"].items():
            metrics = [result[k] for k in ("macro_mape_pct", "worst_duty_mape_pct", "worst_actor_ape_pct")]
            folds = [f"{f['held_out']}:{f['mape_pct']:.2f}" + ("" if all(c["in_range"] for c in f["cases"]) else "*")
                     for f in result["folds"]]
            print(role, bucket["duties"], bucket["identities"], name,
                  *("NA" if x is None else f"{x:.2f}" for x in metrics), *folds)
    for row in report["targets"]:
        print("Final", json.dumps(row))
    for label, bucket in [("baseline", report["buckets"]["final"])] + (
            [("1042=51436", report["sensitivity_1042"]["final"])] if "sensitivity_1042" in report else []):
        for key in ("models", "source_models"):
            for name, m in bucket[key].items():
                print("final", label, key, name, "macro%", m["macro_mape_pct"],
                      "interpolation", m["interpolation_duties"], "mean%", m["interpolation_mape_pct"])
    for row in report.get("sensitivity_1042", {}).get("targets", []):
        print("Final 1042=51436", json.dumps(row))


if __name__ == "__main__":
    main()
