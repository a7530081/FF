"""Offline diagnosis only. Never apply these comparisons to gameplay.

Run python -B variant_estimator.py [--json]. Position and pack folds measure
agreement within the same local source material, not independent TW accuracy.
Unknown HP is never a donor. A layout signature does not prove patch or phase.
"""
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
import json

from check_references import DATA, PROFILE, ROOT, SPAWNS, read, verify
import sys
sys.path.insert(0,str(ROOT / "tools/suite"))
from duty_hp_model import behavior
from estimate_hp import sastasha_role

NOTICE = ("Diagnostic only. No HP changes. Pack IDs are inferred. Equal raw behavior "
          "does not prove equal phase, version or HP. Repeated source values are correlated.")


@dataclass(frozen=True)
class Point:
    identity: tuple  # CFC, territory, sync, base, name, enemy level
    site: int
    pack: str | None
    behavior: dict
    hp: int | None
    source: str
    role: str | None


def load():
    profile = read(PROFILE)
    refs = verify(profile)
    details = {(r["territory"], r["instance"]): r for r in profile["rows"]}
    if any("phase" in r or r.get("estimated") for r in details.values()):
        raise ValueError("review phase or estimated reference")
    absent = {}
    rows, territories, cfcs = [], set(), set()
    for path in sorted((DATA / "duties").glob("cfc-*.json")):
        duty = read(path)["duty"]
        cfc, zone = duty["cfc"], duty["territoryType"]
        if zone in territories or cfc in cfcs or path.stem != f"cfc-{cfc}":
            raise ValueError(f"duplicate or mismatched duty {cfc}/{zone}")
        territories.add(zone)
        cfcs.add(cfc)
        encounter = SPAWNS / f"{zone}.json"
        if not encounter.is_file():
            absent[cfc] = zone
            continue
        doc = read(encounter)
        territory = doc["territory"]
        if (territory["territoryType"], territory["bg"]) != (zone, duty["bg"]):
            raise ValueError(f"wrong map {zone}")
        file = SPAWNS / f"{zone}.hp.json"
        fixed = {}
        if file.exists():
            layout = read(file)
            if layout["territory"] != zone or layout.get("mismatchedLayouts"):
                raise ValueError(f"wrong layout {zone}")
            fixed = dict(layout["hp"])
        seen = set()
        for group in doc["ambient"]:
            base, name = group["bnpcBase"]["value"], group["bnpcName"]["id"]["value"]
            for p in group["points"]:
                site = p["instanceId"]
                if site in seen:
                    raise ValueError(f"duplicate site {zone}/{site}")
                seen.add(site)
                key = (zone, site)
                ref = details.get(key, {})
                hp = fixed.pop(str(site), refs.get(key))
                if hp is not None and (type(hp) is not int or hp <= 0):
                    raise ValueError(f"invalid HP {key}")
                source = ref.get("source", file.name if hp else "")
                role = sastasha_role(name, base) if zone == 1036 else ref.get("role")
                identity = (cfc, zone, duty["levelSync"], base, name, p["level"])
                rows.append(Point(identity, site, p.get("x_arr", {}).get("packId"),
                                  behavior(p), hp, source, role))
        if fixed:
            raise ValueError(f"unmatched layout IDs {zone}")
    return rows, absent


def differences(target, donor):
    """Include actual values for changed or missing fields, including nested links."""
    out = {}
    for key in sorted(target.keys() | donor.keys()):
        values = {k: row[key] for k, row in (("target", target), ("donor", donor)) if key in row}
        if len(values) != 2 or json.dumps(target[key], sort_keys=True) != json.dumps(donor[key], sort_keys=True):
            out[key] = values
    return out


def compare(target, donors, hold_pack=False):
    eligible = []
    audit = []
    for d in donors:
        if d.hp is None or d.identity != target.identity or d.site == target.site:
            continue
        if hold_pack and (not target.pack or not d.pack or target.pack == d.pack):
            continue
        diff = differences(target.behavior, d.behavior)
        if target.role and d.role and target.role != d.role:
            diff["role"] = {"target": target.role, "donor": d.role}
        audit.append(dict(site=d.site, pack=d.pack, source=d.source, role=d.role,
                          reference_hp=d.hp, differences=diff))
        if not diff:
            eligible.append(d)
    values = sorted({d.hp for d in eligible})
    return dict(status=("no_peer" if not audit else "different_behavior" if not eligible
                        else "conflict" if len(values) > 1 else "agreement"),
                matching_sites=len(eligible), packs=len({d.pack for d in eligible if d.pack}),
                sources=len({d.source for d in eligible}), distinct_hp=values, peers=audit)


def summarize(results):
    counts = Counter(r["status"] for _, r in results)
    usable = [(t, r) for t, r in results if r["status"] == "agreement"]
    correct = sum(r["distinct_hp"] == [t.hp] for t, r in usable)
    groups = {t.identity for t, _ in usable}
    return dict(total=len(results), effective=len(usable), correct=correct, wrong=len(usable)-correct,
                exact_rate=correct / len(usable) if usable else None,
                identities=len(groups), territories=len({g[1] for g in groups}),
                conflicts=counts["conflict"], no_peer=counts["no_peer"],
                different_behavior=counts["different_behavior"],
                multi_donor=sum(r["matching_sites"] >= 2 for _, r in usable),
                multi_source=sum(r["sources"] >= 2 for _, r in usable))


def analyze(rows, absent=None):
    groups = defaultdict(list)
    for row in rows:
        if row.hp is not None:
            groups[row.identity].append(row)
    known = [r for r in rows if r.hp is not None]
    missing = [r for r in rows if r.hp is None]
    folds, failures = {}, []
    for mode in ("site", "pack"):
        results = [(r, compare(r, groups[r.identity], mode == "pack")) for r in known]
        folds[mode] = summarize(results)
        for r, result in results:
            if result["status"] == "conflict" or (
                    result["status"] == "agreement" and result["distinct_hp"] != [r.hp]):
                failures.append(dict(mode=mode, site=r.site, identity=r.identity,
                                     expected=r.hp, result=result))
    candidates = []
    for r in missing:
        if not groups[r.identity]:
            continue
        candidates.append(dict(identity=r.identity, site=r.site, pack=r.pack, role=r.role,
                               site_fold=compare(r, groups[r.identity]),
                               pack_fold=compare(r, groups[r.identity], True)))
    return dict(notice=NOTICE, missing_maps=absent or {}, populated_duties=len({r.identity[0] for r in rows}), known=len(known),
                missing=len(missing), without_identity_peer=len(missing)-len(candidates),
                missing_pack_ids=sum(not r.pack for r in rows), validation=folds,
                failures=failures, candidates=candidates)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="include every peer and field difference")
    args = parser.parse_args()
    report = analyze(*load())
    if not args.json:
        for item in report["candidates"]:
            for mode in ("site_fold", "pack_fold"):
                item[mode].pop("peers")
        report["failures"] = len(report["failures"])
    print(json.dumps(report, indent=2, ensure_ascii=True))
