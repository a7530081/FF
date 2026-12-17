"""Read-only sensitivity audit. Run python -B source_sensitivity.py.

The historical target is compared only after all model scenarios are computed.
No network access, estimates for release, or persistent output.
"""
import json
from collections import defaultdict
from dataclasses import replace
from statistics import median
from urllib.parse import urlsplit

import estimate_hp as hp


HISTORY = "https://forums.somethingawful.com/showthread.php?noseen=0&pagenumber=17&perpage=40&threadid=3778738"
ALTERNATE = "https://ffxiv.gamerescape.com/wiki/Isgebind"
LOCAL = "local:1036.hp"
ZONES = {1036, 1037, 1038, 1041, 1042}


def origin(url):
    if url == LOCAL:
        return LOCAL  # layout provenance has no web hostname; independence is unknown
    parsed = urlsplit(url)
    if not parsed.hostname or parsed.scheme not in ("https", "http"):
        raise ValueError("missing web origin")
    return parsed.hostname.rstrip(".").lower()


def vote(rows, level, key):
    """Take the median within each unit, then one vote per unit."""
    units = defaultdict(list)
    for r in rows:
        units[key(r)].append(r.hp / (r.level ** 2))
    if not units:
        raise ValueError("empty training set")
    return round(median(median(v) for v in units.values()) * level ** 2)


def fits(rows, target):
    return (len(rows) >= 2 and min(r.level for r in rows) <= target.level <= max(r.level for r in rows)
            and min(r.sync for r in rows) <= target.sync <= max(r.sync for r in rows))


def scenario(rows, target, urls):
    if len(rows) != 5 or {r.zone for r in rows} != ZONES or target.zone != 1039 or target.hp is not None:
        raise ValueError("unexpected calibration or target")
    if any(r.role != "final" or not 0 < r.level <= r.sync < 50 for r in [*rows, target]):
        raise ValueError("unsupported category")
    hosts = {t: origin(url) for t, url in urls.items()}

    def by_duty(r):
        return r.zone

    def by_page(r):
        return urls[r.zone].split("#", 1)[0]

    def by_host(r):
        return hosts[r.zone]

    folds = []
    for host in sorted(set(hosts.values())):
        train = [r for r in rows if by_host(r) != host]
        cases = []
        for held in rows:
            if by_host(held) != host:
                continue
            c = dict(zone=held.zone, observed=held.hp)
            if len(train) < 2:
                c.update(status="insufficient_duties")
            else:
                pred = vote(train, held.level, by_duty)
                c.update(status="interior" if fits(train, held) else "edge_only",
                         predicted=pred, ape_pct=abs(pred-held.hp)*100/held.hp)
            cases.append(c)
        folds.append(dict(held_host=host, train=[r.zone for r in train], cases=cases))
    dropped = []
    for held in rows:
        train = [r for r in rows if r.zone != held.zone]
        dropped.append(dict(removed=held.zone, in_span=fits(train, target),
                            diagnostic_hp=vote(train, target.level, by_duty)))
    return dict(training=[dict(zone=r.zone, level=r.level, sync=r.sync, hp=r.hp, source=urls[r.zone])
                          for r in rows],
                duty_vote=vote(rows, target.level, by_duty),
                page_vote=vote(rows, target.level, by_page),
                hostname_vote=vote(rows, target.level, by_host),
                leave_one_out=dropped, leave_host_out=folds,
                interior_host_cases=sum(c["status"]=="interior" for f in folds for c in f["cases"]))


def diagnostic():
    samples, targets, excluded = hp.load()
    report = hp.analyse(samples, targets, excluded)
    groups, mixed = hp.group_samples(samples)
    if any(r["key"][0] == "final" for r in mixed):
        raise ValueError("conflicting finals")
    rows = [v[0] for _, v in sorted(groups["final"].items())]
    target, = [r for r in targets if r.zone == 1039]
    if (target.site, target.name, target.level, target.sync) != (3446839, 444, 24, 27):
        raise ValueError("unexpected target")
    profile = hp.read(hp.PROFILE)
    urls = {r.zone: LOCAL if r.source == "1036.hp" else profile["sources"][r.source]["url"] for r in rows}
    base = scenario(rows, target, urls)
    old, = [r for r in rows if r.zone == 1042]
    if (old.site, old.name, old.hp) != (4001014, 1680, 47684) or ALTERNATE not in profile["sources"][old.source]["basis"]:
        raise ValueError("review alternative source")
    changed = [replace(r, hp=51436) if r.zone == 1042 else r for r in rows]
    alt = scenario(changed, target, {**urls, 1042: ALTERNATE})
    for source, result in ((report, base), (report["sensitivity_1042"], alt)):
        item, = [t for t in source["targets"] if t["territory"] == target.zone]
        if item["hp"]["level2"] != result["duty_vote"]:
            raise ValueError("level-squared model drift")

    # Never use the historical observation for model selection, fitting or thresholds.
    model, = [r for r in profile["modelRows"] if r["territory"] == target.zone]
    if (model["instance"], model["base"], model["name"], model["level"]) != hp.TARGETS[target.zone]:
        raise ValueError("target metadata mismatch")
    metadata = dict(status="hold-version", historicalHp=10948, historicalUrl=HISTORY)
    if any(model.get(k) != v for k,v in metadata.items()):
        raise ValueError("review historical metadata")
    gap = base["duty_vote"] - metadata["historicalHp"]
    return dict(status="hold-version", baseline=base, alternative_1042=alt,
                historical_only=dict(**metadata, delta=gap, signed_pct=100*gap/metadata["historicalHp"],
                                     use="pre-6.1 conflict only, not present-version accuracy"),
                limits=["A shared hostname is a dependence proxy, not proof of independent measurements.",
                        "Local layout origin is not a verified independent website.",
                        "No independent interior hostname validation near level 24. Gap from 17 to 32.",
                        "Alternative replaces one observation and uses its own URL; never a sixth vote."])


if __name__ == "__main__":
    print(json.dumps(diagnostic(), indent=2, allow_nan=False))
