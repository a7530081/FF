"""Offline challenge set for the frozen, normal 4-player ARR final-boss fit.

Run python -B -X utf8 external_finals.py [--json]. No model selection, write
path, live measurements or transfer of holdout values into the source tables.
"""
import argparse
from dataclasses import dataclass
import json
from statistics import fmean, median
from urllib.parse import urlsplit

import estimate_hp as hp
from duty_hp_model import MODEL, eligible


TRAIN = (1036, 1037, 1038, 1041, 1042)
METHODS = ("level2", "field", "near_field", "sync_g")
FANDOM = "https://finalfantasy.fandom.com/wiki/"
PLAYER = "https://forums.somethingawful.com/showthread.php?noseen=0&pagenumber={}&perpage=40&threadid=3778738"


@dataclass(frozen=True)
class Challenge:
    duty: str
    final: str
    level: int
    sync: int
    readings: tuple[tuple[str, int], ...] = ()


# These observations are never training candidates. The additional two cases
# without a verified final HP stay OPEN and never enter any error denominator.
EXTRA = (
    Challenge("Halatali", "Tangata", 20, 23,
              ((FANDOM + "Halatali", 7434), (PLAYER.format(16), 8010))),
    Challenge("Qarn", "Adjudicator", 35, 37),
    Challenge("Cutter's Cry", "Chimera", 38, 40,
              ((FANDOM + "Final_Fantasy_XIV_enemies/Chimeras", 48480),)),
    Challenge("Dzemael Darkhold", "Batraal", 44, 46),
    Challenge("Aurum Vale", "Miser's Mistress", 47, 49,
              ((FANDOM + "Final_Fantasy_XIV_enemies/Seedkin", 63403),
               ("https://ffxiv.gamerescape.com/wiki/Miser%27s_Mistress", 67513))),
)


def historical(profile, targets):
    cases = []
    for zone, duty, final, source, page, value, condition in (
        (1039, "Toto-Rak", "Graffias", "pre61-toto", 17, 10948, 1),
        (1040, "Haukke Manor", "Lady Amandine", "pre61-manor", 21, 13204, 6),
    ):
        target, = [t for t in targets if t.zone == zone]
        ref, = [r for r in profile["historicalRows"] if r["territory"] == zone and r["role"] == "final"]
        origin = profile["historicalSources"][source]
        if (target.hp is not None or target.role != "final" or "phase" in ref or
                (target.site, target.base, target.name, target.level) != hp.TARGETS[zone] or
                tuple(ref[key] for key in ("instance", "base", "name", "level")) != hp.TARGETS[zone] or
                (ref["source"], ref["hp"], origin["cfc"], origin["sync"], origin["url"]) !=
                (source, value, condition, target.sync, PLAYER.format(page))):
            raise ValueError(f"review historical body and source of {zone}")
        cases.append(Challenge(duty, final, target.level, target.sync, ((origin["url"], ref["hp"]),)))
    return tuple(cases)


def predict(train, levels, case):
    """Predictions depend only on frozen training finals, level and sync."""
    if (not 0 < case.level <= case.sync < 50 or len(train) != 5 or
            len({x.zone for x in train}) != 5 or len({x.level for x in train}) != 5 or
            any(x.zone <= 0 or x.role != "final" for x in train)):
        raise ValueError("unsupported sample or challenge")
    field = levels[case.level]["maxHp"]
    growth = levels[case.level]["g"]
    if field <= 0 or growth <= 0:
        raise ValueError("invalid level table")
    # Use unrounded field HP, matching estimate_hp. If levels tie, choose
    # the lower one first. Use exactly three distinct levels for the median.
    nearest = sorted(train, key=lambda x: (abs(x.level - case.level), x.level))[:3]
    near = median(x.hp / x.field for x in nearest)
    ratios = [x.hp / x.level ** 2 for x in train]
    by_zone = {x.zone: [x] for x in train}
    # Reuse the original scale functions and fitting routine. An external
    # target has no local placement; zero IDs here are never persisted.
    target = hp.Actor(0, 0, 0, case.level, case.sync, "final", field, growth)
    forecast = {"near_field": round(near * field)}
    for key in ("level2", "field", "sync_g"):
        scale = hp.MODELS[key]
        factor, lo, hi = hp.fit(by_zone, scale, target.zone)
        forecast[key] = round(factor * scale(target))
    inside = hp.within_span(case, lo, hi, [x.sync for x in train])
    return dict(predicted=forecast, nearest_levels=[x.level for x in nearest],
                span="interior" if inside else "extrapolation",
                level2_envelope=[round(k * case.level ** 2) for k in (min(ratios), max(ratios))])


def score(predicted, readings):
    pages = {}
    for url, value in readings:
        page = url.split("#", 1)[0]
        parsed = urlsplit(page)
        if (parsed.scheme != "https" or not parsed.hostname or type(value) is not int or
                value <= 0 or pages.setdefault(page, value) != value):
            raise ValueError("invalid or conflicting same-page evidence")
    # Reposts of an identical number must not affect the per-duty average.
    values = sorted(set(pages.values()))
    return dict(values=values, signed_pct={
        key: [100 * (estimate - value) / value for value in values] for key, estimate in predicted.items()
    })


def summary(rows):
    """One contribution per dungeon, including when sources disagree."""
    if len({row["duty"] for row in rows}) != len(rows):
        raise ValueError("repeated duty")
    if not rows:
        return None
    metrics = {}
    for method in METHODS:
        errors = [[abs(e) for e in row["signed_pct"][method]] for row in rows]
        metrics[method] = dict(mape=fmean(map(fmean, errors)), worst=max(map(max, errors)),
                               source_range=[fmean(map(f, errors)) for f in (min, max)])
    return dict(duties=len(rows), metrics=metrics)


def report():
    profile = hp.read(hp.PROFILE)
    samples, targets, _ = hp.load(profile)
    # Require the existing calibration and the original review state. Only
    # finals count; adding ordinary mobs must not shift this training set.
    if eligible(profile, next(r for r in profile["modelRows"] if r["territory"] == 1039)):
        raise ValueError("historical hold changed")
    groups, mixed = hp.group_samples(samples)
    train = [groups["final"][zone][0] for zone in sorted(groups["final"])]
    if (tuple(x.zone for x in train) != TRAIN or len({x.level for x in train}) != len(train) or
            any(m["key"][0] == "final" for m in mixed) or
            sum(x.role == "final" for x in samples) != len(train)):
        raise ValueError("frozen five-duty calibration changed")
    calibration = profile["models"][MODEL]["calibration"]
    for x, row in zip(train, calibration, strict=True):
        if (x.zone, x.site, x.base, x.name, x.level, x.sync, x.hp, x.source) != tuple(
                row[k] for k in ("territory", "instance", "base", "name", "level", "sync", "hp", "source")):
            raise ValueError("training identity or HP drift")
    publishers = {row["publisher"] for row in calibration}
    levels = {row["level"]: row for row in hp.read(hp.DATA / "monster-hp-v3.json")["maxHpByLevel"]}
    cases = sorted((*EXTRA, *historical(profile, targets)), key=lambda c: c.level)
    if len({c.duty for c in cases}) != len(cases):
        raise ValueError("repeated challenge")
    rows = []
    for case in cases:
        fit = predict(train, levels, case)
        known = score(fit["predicted"], case.readings)
        other = score(fit["predicted"], [(url, val) for url, val in case.readings
                                         if urlsplit(url).hostname not in publishers])
        rows.append(dict(duty=case.duty, final=case.final, level=case.level, sync=case.sync,
                         status="held_out" if known["values"] else "OPEN", readings=case.readings,
                         **fit, **known, different_host=other))
    result = dict(training=TRAIN, cases=rows, scope="Historical or undated figures only. No TW measurements.")
    for span in ("interior", "extrapolation"):
        matched = [r for r in rows if r["span"] == span and r["values"]]
        others = [dict(duty=r["duty"], **r["different_host"]) for r in matched if r["different_host"]["values"]]
        result[span] = dict(all=summary(matched), different_host=summary(others))
    return result


def table(result):
    yield "|尾王|最低／同步|參考 HP|等級²|全體野外倍率|近三等級倍率|同步 × g|等級² 倍率範圍|"
    yield "|---|---|---|---:|---:|---:|---:|---|"
    for row in result["cases"]:
        who = row["final"] + (" ※" if row["span"] == "extrapolation" else "")
        values = "／".join(map(str, row["values"])) or "OPEN"
        cells = [who, f"{row['level']}／{row['sync']}", values,
                 *(str(row["predicted"][k]) for k in METHODS), "–".join(map(str, row["level2_envelope"]))]
        yield "|" + "|".join(cells) + "|"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    data = report()
    if args.json:
        print(json.dumps(data, indent=2, allow_nan=False))
    else:
        print(data["scope"])
        print(*table(data), sep="\n")
        for name in ("interior", "extrapolation"):
            print(name, json.dumps(data[name], allow_nan=False))
