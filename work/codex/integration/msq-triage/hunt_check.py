"""Audit unresolved hunts using quest objectives, placement identities and count evidence.

This tool never generates a death event. A map hint, a name candidate or a
repeated placement is insufficient to certify a distinct combat target.
"""
from collections import Counter
import json
from pathlib import Path

from paired import ROOT, msq_batch
from locate import volume, catalog, check

HERE = Path(__file__).resolve().parent


def classify(step):
    todo, = step["todos"]
    qty = todo["qty"]
    seen = set()
    ambiguous = set()
    ids = set()
    reasons = set()
    candidates = []
    if not step["kills"]:
        reasons.add("missing-listener")
    for mob in step["kills"]:
        base = mob["bnpcBaseId"]
        names = mob.get("names") or []
        name = names[0].get("bnpcNameId") if len(names) == 1 else None
        status = mob.get("nameStatus")
        if not name or status != "bound-reference-observation":
            reasons.add("unverified-name")
        if mob["todoIndex"] != todo["index"]:
            reasons.add("other-objective")
        sites = []
        for pos in mob.get("placement", {}).get("levelRows", []):
            key = (pos.get("territoryId"), pos.get("levelRow"))
            if not all(key) or pos.get("levelType") != 9 or pos.get("levelObject") != base:
                reasons.add("indirect-location")
                continue
            if key in seen:
                ambiguous.add(key)
            seen.add(key)
            sites.append(key)
        if not sites:
            reasons.add("missing-placement")
        ids.add(base)
        candidates.append(dict(base=base, nameSource=status, sites=sites))
    if ambiguous:
        reasons.add("shared-site")
    if not qty or len(seen) != qty:
        reasons.add("placement-count")
    if len(ids) != len(candidates):
        reasons.add("repeated-base")
    return dict(quantity=qty, distinctSites=len(seen), flags=sorted(reasons), candidates=candidates)


def audit():
    pending = json.loads((HERE/"remaining.json").read_bytes())
    check(catalog()[0] == json.loads((HERE/"offline.json").read_bytes())["catalog"], "catalog changed")
    ids = [i for batch in pending["marginalBatches"] for i in batch["potential"]]
    check(len(ids) == len(set(ids)) == pending["remainingAfterSource"], "bad work queue")
    by_id = {q: row for v in catalog()[1] for q,row in volume(v).items()}
    checks = []
    for q in ids:
        stages = [s["seq"] for s in by_id[q]["steps"] if s["block"] == "kill"]
        if not stages:
            continue
        ctx = msq_batch.context(ROOT,q)
        for seq in stages:
            step, = [s for s in ctx["definition"]["steps"] if s["seq"] == seq]
            checks.append(dict(quest=q, seq=seq, **classify(step)))
    return dict(quests=len({r["quest"] for r in checks}), stages=len(checks),
                reviewOnly=[[r["quest"],r["seq"]] for r in checks if not r["flags"]],
                overlappingFlags=Counter(k for r in checks for k in r["flags"]), rows=checks)


if __name__ == "__main__":
    print(json.dumps(audit(),sort_keys=True))
