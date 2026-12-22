"""Reconcile existing offline claims and duty evidence. No host, character or save access."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import locate as m

sys.path.insert(0, str(HERE.parent / "expansion-duty"))
import compare
sys.path.insert(0, str(m.ROOT / "work/original-client-run"))
import msq_runtime


def service_evidence(casts):
    run = "services-4b7qkhkx"
    expected = {d["cfc"]: (d["territory"], len(d["actors"])) for d in casts}
    complete, specials = [], {}
    seen = set()
    for log in sorted((m.ROOT / m.RESULTS / run).glob("*.log")):
        for line in m.read(log.relative_to(m.ROOT)).splitlines():
            if not line.startswith(b"SERVICE_REPORT "):
                continue
            report = json.loads(line[len(b"SERVICE_REPORT "):])
            rows = list(cast_rows(report))
            found = {r["cfc"]: (r["territory"], r["castKits"]) for r in rows}
            m.check(len(found) == len(rows), "duplicate service CFC")
            seen.update(found)
            if expected and expected.items() <= found.items():
                complete.append(log.name)
            for r in rows:
                for key in ("tidalBound", "moogleBound", "thunderBound"):
                    if r.get(key):
                        specials.setdefault(key, dict(cfc=r["cfc"], log=log.name))
    m.check(complete, "no single service profile loaded every configured cast kit")
    return dict(run=run, observedCfc=sorted(seen), matchingProfiles=complete,
                expectedKits={k: v[1] for k, v in expected.items()}, separateBindings=specials)


def cast_rows(obj):
    if isinstance(obj, dict):
        if "castKits" in obj:
            yield obj
        else:
            for value in obj.values():
                yield from cast_rows(value)
    elif isinstance(obj, list):
        for value in obj:
            yield from cast_rows(value)


def audit():
    baseline = m.baseline(m.DEFAULT)
    catalog, versions = m.catalog()
    by_id = {i: v for v in versions for i in m.volume(v) if i != msq_runtime.ESCORT}
    front = msq_runtime.load_manifest(m.ROOT / m.TABLE)
    m.check(set(front) == set(by_id) | {msq_runtime.ESCORT}, "front manifest mismatch")
    m.check(set(by_id) == {r["id"] for r in baseline["rows"]}, "baseline scope mismatch")
    checks = m.precheck(sorted(by_id))
    buckets = defaultdict(Counter)
    gaps = defaultdict(list)
    reviewed = {}
    variants = defaultdict(list)
    for row in checks["rows"]:
        q = row["quest"]
        extra = row.get("supplemental")
        m.check(row["receipt"] and row["route"] != "source-only", f"no baseline receipt {q}")
        if row["route"] == "previously-paid":
            m.check(not extra, f"overlapping credit {q}")
            kind = "baseline"
        elif extra and extra["status"] in ("paid", "synthetic-duty-paid", "synthetic-solo-paid"):
            kind = extra["optIn"] or extra["status"]
            variants[kind].append(q)
            if kind == "synthetic-duty-paid":
                proof = m.unique(json.loads(m.read(Path(extra["receipt"])))["rows"], q)
                reviewed[proof["cfc"]] = dict(quest=q, ground=proof["ground"],
                    registration=proof["liveRegistration"], combat=proof["verifiedCombat"])
        else:
            kind = "unresolved"
            gaps[row["code"]].append([q, row["sequence"]])
        buckets[by_id[q]][kind] += 1

    keys = compare.main_keys()
    m.check(compare.INDEX.read_text(encoding="utf-8-sig") == compare.render(keys), "index changed")
    snapshot = json.loads(m.read((HERE.parent / "expansion-duty/readiness.json").relative_to(m.ROOT)))["rows"]
    m.check(len(snapshot) == len(keys) and {r["cfc"] for r in snapshot} == set(keys), "duty scope mismatch")
    casts = json.loads(m.read(Path("data/original-client/spawns/encounters/duty-cast-rules.json")))["duties"]
    actors = [a for d in casts for a in d["actors"]]
    rules = sorted(d["cfc"] for d in casts)
    m.check(len(set(rules)) == len(rules), "duplicate cast rule")
    return dict(catalog=catalog, baseline=m.DEFAULT, historicalReceipts=True, liveTest=False,
                frontRows=len(front), separate=msq_runtime.ESCORT, checked=checks["unique"],
                receiptFiles=checks["receiptFiles"], totals=sum(buckets.values(), Counter()),
                chapters=buckets, conditional=variants, firstBlockerQuestAndSeq=gaps,
                readinessSnapshot=dict(rows=len(keys), states=Counter(r["state"] for r in snapshot),
                    victoryBound=sum(r["victoryBound"] for r in snapshot)),
                serviceEvidence=service_evidence(casts), syntheticDuty=reviewed,
                trialCasts=dict(cfc=rules, actors=len(actors),
                    steps=sum(len(a["casts"]) for a in actors), matches=sorted(set(rules) & reviewed.keys()),
                    expansionMatches=sorted(set(rules) & keys.keys())))


if __name__ == "__main__":
    print(json.dumps(audit(), ensure_ascii=False, sort_keys=True, indent=2))
