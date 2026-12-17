"""Local, offline diagnostics for explicitly classified normal dungeon actors.

Input comes from estimate_hp.load() (unique four-player duties per zone).
No role discovery, registration, or extrapolation. Run python -B local_estimator.py.
"""
from collections import Counter, defaultdict
from dataclasses import replace
import json
from statistics import fmean, median

from estimate_hp import load


def _cohort(rows, target):
    return [r for r in rows if r.role == "normal" and
            (r.zone, r.level, r.sync) == (target.zone, target.level, target.sync)]


def _names(rows):
    groups = defaultdict(list)
    for row in rows:
        if any(type(n) is not int or n <= 0 for n in (row.name, row.site, row.hp)):
            raise ValueError("invalid known identity or HP")
        groups[row.name].append(row)
    return groups


def _fit(groups, blocked_sources=None):
    hp, mixed = {}, []
    for name, rows in sorted(groups.items()):
        if blocked_sources is not None and any(not r.source or r.source in blocked_sources for r in rows):
            continue
        values = {r.hp for r in rows}
        if len(values) != 1:
            mixed.append(name)
        else:
            hp[name] = rows[0].hp
    result = dict(training_names=sorted(hp), conflicting_names=mixed)
    if len(hp) < 3:
        return dict(result, status="insufficient_names")
    center = median(hp.values())
    # MAD can be zero even with two giants. Inspect both tails separately.
    extremes = sorted(n for n, v in hp.items() if v >= 2 * center or v * 2 <= center)
    return dict(result, status="reject_extreme" if extremes else "exploratory_only",
                diagnostic_median=center, mad=median(abs(v - center) for v in hp.values()),
                minimum=min(hp.values()), maximum=max(hp.values()), extreme_names=extremes)


def estimate(rows, target, *, blocked_sources=None):
    """Only infer an unmeasured normal actor. Remove its entire name and site."""
    if (target.role != "normal" or target.hp is not None or not 0 < target.level <= target.sync < 50
            or any(type(n) is not int or n <= 0 for n in (target.zone, target.site, target.name))):
        raise ValueError("explicit unmeasured normal dungeon actor required")
    groups = _names(_cohort(rows, target))
    withheld = {target.name}
    withheld.update(n for n, refs in groups.items() if any(r.site == target.site for r in refs))
    result = _fit({n: refs for n, refs in groups.items() if n not in withheld}, blocked_sources)
    if result["status"] == "exploratory_only":
        result["hp"] = round(result["diagnostic_median"])
    return result


def _scores(folds):
    accepted = [f for f in folds if "hp" in f]
    errors = [100 * (f["hp"] - f["observed"]) / f["observed"] for f in accepted]
    return dict(total=len(folds), scored=len(errors), statuses=dict(Counter(f["status"] for f in folds)),
                mape_pct=fmean(map(abs, errors)) if errors else None,
                bias_pct=fmean(errors) if errors else None, worst_pct=max(map(abs, errors), default=None))


def validate(rows, zones=range(1036, 1043)):
    rows = list(rows)
    cohorts = {}
    for zone in zones:
        normal = [r for r in rows if r.zone == zone and r.role == "normal"]
        if not normal:
            cohorts[str(zone)] = {"status": "no_labeled_normals"}
        for level, sync in sorted({(r.level, r.sync) for r in normal}):
            groups = _names(r for r in normal if (r.level, r.sync) == (level, sync))
            summary = _fit(groups)
            folds, independent = [], []
            for name, refs in sorted(groups.items()):
                if name in summary["conflicting_names"]:
                    continue  # no unique observed label for scoring
                target = replace(refs[0], hp=None, source="")
                sources = {r.source for r in refs}
                for dest, blocked in ((folds, None), (independent, sources)):
                    if blocked is not None and not all(sources):
                        result = {"status": "unknown_source"}
                    else:
                        result = estimate(rows, target, blocked_sources=blocked)
                    dest.append(dict(result, name=name, observed=refs[0].hp, sources=sorted(sources)))
            cohorts[f"{zone}/{level}/{sync}"] = dict(
                full_cohort=summary, leave_name_out=dict(_scores(folds), folds=folds),
                leave_source_out=dict(_scores(independent), folds=independent))
    result = dict(cohorts=cohorts)
    for mode in ("leave_name_out", "leave_source_out"):
        result[mode] = _scores([f for c in cohorts.values() if mode in c for f in c[mode]["folds"]])
    return result


if __name__ == "__main__":
    print(json.dumps(validate(load()[0]), indent=2, allow_nan=False))
