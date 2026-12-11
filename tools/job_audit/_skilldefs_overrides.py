"""Validate curated job override files against generated TC skill definitions.

Usage:
  python tools/job_audit/_skilldefs_overrides.py [override.json ...]
Default: every data/jobs/generated/overrides/*.json except schema.json.
Writes evidence/jobs/skill-defs-override-validation.json (includes a self-test that
mutates the first file to prove each error rule fires).

Errors (block loading):
  E-job            job folder missing, or job is the limited job (BLU) which is out of draft scope
  E-disp-missing   a generated action id has no disposition
  E-disp-dup       an action id has more than one disposition
  E-disp-unknown   disposition names an id that is not in the generated job
  E-name           disposition name differs from the verbatim generated TC name
  E-disp-field     evolve without evolvesFrom / replace without replacedBy / evolvesFrom not in job
  E-pool-empty     draftPool.entries is empty (never means 'allow all')
  E-pool-all       draftPool contains every generated action
  E-pool-id        pool id unknown, duplicated, or its disposition is not keep/replace
  E-pool-cond      pool contains a limit break or a conditional-only follow-up row
  E-pool-level     pool minPermanentLevel below the sheet unlock level with no adaptedValues entry for it
  E-adapt-reason   adaptedValues entry without adaptationReason
  E-adapt-id       adaptedValues id not in the generated job
  E-handler        adaptedValues / verified externalValues gameplayKey has no engine string literal
  E-bracket        strategyBrackets not contiguous from the job's first level to 100
Warnings:
  W-evolve-link    evolvesFrom not backed by ReplaceAction / ActionIndirection / combo links
  W-pending        externalValues or strategyBrackets still pending
  W-handler        pending externalValues gameplayKey has no engine literal yet
  W-status         curationStatus is not 'reviewed' (engine must not load it)
"""
from __future__ import annotations

import copy
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GEN = ROOT / "data" / "jobs" / "generated"
OVR = GEN / "overrides"
OUT = ROOT / "evidence" / "jobs" / "skill-defs-override-validation.json"
ENGINE_DIRS = [ROOT / "src" / "Reimagined.Combat", ROOT / "src" / "Reimagined.Runs"]
POOLABLE = {"keep", "replace"}


def engine_literals():
    lits = set()
    for d in ENGINE_DIRS:
        for p in d.rglob("*.cs"):
            lits.update(re.findall(r'"([A-Za-z][A-Za-z0-9]*)"', p.read_text("utf-8", errors="replace")))
    return lits


def links_of(rec):
    """Action ids this record is linked to through generated replacement / combo data."""
    out = set()
    rp = rec.get("replacements") or {}
    for x in rp.get("replaceAction", []):
        out.add(x["base"]["id"])
        out.add(x["replacement"]["id"])
    for x in rp.get("followUps", []) + rp.get("followsFrom", []):
        out.add(x["id"])
    cp = (rec.get("sheet") or {}).get("comboPredecessor") or {}
    if cp.get("id"):
        out.add(cp["id"])
    return out


def required_status_names(rec):
    names = {s.get("name") for s in (rec.get("statuses") or {}).get("required", []) if s.get("name")}
    for side in ("primaryCost", "secondaryCost"):
        it = ((rec.get("sheet") or {}).get(side) or {}).get("interpretation") or {}
        rs = it.get("requiresStatus")
        if isinstance(rs, dict) and rs.get("name"):
            names.add(rs["name"])
    return names


def grants_required_status(src, rec):
    """src's own text grants a status that rec's sheet cost / requirement needs."""
    names = required_status_names(rec)
    texts = [b.get("text") or "" for b in src["parsed"]["levelBrackets"]]
    return sorted(n for n in names if any(n in t for t in texts))


def validate(ov: dict, literals: set) -> dict:
    errors, warnings = [], []

    def err(code, msg):
        errors.append({"code": code, "message": msg})

    def warn(code, msg):
        warnings.append({"code": code, "message": msg})

    job = ov.get("job", "")
    folder = GEN / job.lower()
    if not (folder / "actions.json").exists():
        err("E-job", f"no generated folder for job {job!r}")
        return {"errors": errors, "warnings": warnings}
    gen = json.loads((folder / "actions.json").read_text("utf-8"))
    recs = {r["id"]: r for r in gen["actions"]}
    if any(r["flags"].get("limitedJob") for r in recs.values()):
        err("E-job", f"{job} is a limited job (ClassJob IsLimitedJob); out of draft scope")

    if ov.get("curationStatus") != "reviewed":
        warn("W-status", f"curationStatus={ov.get('curationStatus')!r}; engine must not load this file")

    # dispositions
    disp = {}
    for d in ov.get("dispositions", []):
        aid = d.get("actionId")
        if aid in disp:
            err("E-disp-dup", f"action {aid} has more than one disposition")
            continue
        disp[aid] = d
        if aid not in recs:
            err("E-disp-unknown", f"disposition for action {aid} which is not in generated {job}")
            continue
        if d.get("name") != recs[aid]["name"]:
            err("E-name", f"action {aid}: name {d.get('name')!r} != generated {recs[aid]['name']!r}")
        kind = d.get("disposition")
        if kind not in ("keep", "evolve", "replace", "innate", "passive", "tactical", "not-applicable"):
            err("E-disp-field", f"action {aid}: unknown disposition {kind!r}")
        if not d.get("reason") or len(d["reason"]) < 8:
            err("E-disp-field", f"action {aid}: reason missing or too short")
        if kind == "evolve":
            src = d.get("evolvesFrom")
            if src is None or src not in recs:
                err("E-disp-field", f"action {aid}: evolve needs evolvesFrom naming an action of this job")
            elif src not in links_of(recs[aid]) and aid not in links_of(recs[src]) and not grants_required_status(recs[src], recs[aid]):
                warn("W-evolve-link", f"action {aid} evolvesFrom {src}: no ReplaceAction/ActionIndirection/combo/status-grant link in generated data")
        if kind == "replace" and not d.get("replacedBy"):
            err("E-disp-field", f"action {aid}: replace needs replacedBy")
    for aid in recs:
        if aid not in disp:
            err("E-disp-missing", f"generated action {aid} {recs[aid]['name']} has no disposition")

    # draft pool
    entries = (ov.get("draftPool") or {}).get("entries")
    if not entries:
        err("E-pool-empty", "draftPool.entries is empty; an empty pool never means 'allow all'")
        entries = []
    pool_ids = [e.get("actionId") for e in entries]
    if entries and set(pool_ids) >= set(recs):
        err("E-pool-all", "draftPool contains every generated action; the pool must be a curated subset")
    adapted_levels = {(a.get("actionId"), a.get("gameplayKey")) for a in ov.get("adaptedValues", [])}
    seen = set()
    for e in entries:
        aid = e.get("actionId")
        if aid in seen:
            err("E-pool-id", f"pool duplicates action {aid}")
        seen.add(aid)
        if aid not in recs:
            err("E-pool-id", f"pool action {aid} not in generated {job}")
            continue
        if not e.get("reason"):
            err("E-pool-id", f"pool action {aid} has no reason")
        kind = (disp.get(aid) or {}).get("disposition")
        if kind not in POOLABLE:
            err("E-pool-id", f"pool action {aid} has disposition {kind!r}; only keep/replace may be offered")
        fl = recs[aid]["flags"]
        if fl.get("limitBreakTier") or fl.get("conditionalOnly"):
            err("E-pool-cond", f"pool action {aid} is a limit break or conditional-only follow-up")
        lvl = e.get("minPermanentLevel")
        unlock = recs[aid]["sheet"]["unlockLevel"] or 0
        if lvl is not None and lvl < unlock and (aid, "minPermanentLevel") not in adapted_levels:
            err("E-pool-level", f"pool action {aid} offered at Lv{lvl} before sheet unlock Lv{unlock} without an adaptedValues entry")

    # adapted values
    for a in ov.get("adaptedValues", []):
        aid = a.get("actionId")
        if not a.get("adaptationReason"):
            err("E-adapt-reason", f"adaptedValues action {aid} key {a.get('gameplayKey')}: adaptationReason is mandatory")
        if aid not in recs:
            err("E-adapt-id", f"adaptedValues action {aid} not in generated {job}")
        key = a.get("gameplayKey")
        if key != "minPermanentLevel" and key not in literals:
            err("E-handler", f"adaptedValues key {key!r} has no engine handler literal")

    for x in ov.get("externalValues", []):
        key = x.get("gameplayKey")
        if x.get("status") == "verified":
            if key not in literals:
                err("E-handler", f"externalValues key {key!r} verified but has no engine handler literal")
        else:
            warn("W-pending", f"externalValues {x.get('subject')!r} pending ({x.get('source')})")
            if key not in literals:
                warn("W-handler", f"externalValues key {key!r} has no engine handler literal yet")

    # strategy brackets
    br = sorted(ov.get("strategyBrackets", []), key=lambda b: b.get("fromLevel", 0))
    first = min((r["sheet"]["unlockLevel"] for r in recs.values() if (r["sheet"]["unlockLevel"] or 0) > 0), default=1)
    expect = first
    for b in br:
        if b.get("fromLevel") != expect or b.get("toLevel", 0) < b.get("fromLevel", 0):
            err("E-bracket", f"strategy bracket {b.get('fromLevel')}-{b.get('toLevel')} does not continue from Lv{expect}")
        expect = (b.get("toLevel") or 0) + 1
        if b.get("status") != "recorded":
            warn("W-pending", f"strategy bracket {b.get('fromLevel')}-{b.get('toLevel')} pending ({b.get('strategyRef')})")
    if expect != 101:
        err("E-bracket", f"strategy brackets end at Lv{expect - 1}, must reach 100")

    return {"errors": errors, "warnings": warnings,
            "counts": {"generatedActions": len(recs), "dispositions": len(disp), "pool": len(entries),
                       "byDisposition": {k: sum(1 for d in disp.values() if d.get("disposition") == k)
                                         for k in ("keep", "evolve", "replace", "innate", "passive", "tactical", "not-applicable")}}}


def self_test(ov: dict, literals: set) -> list:
    cases = []

    def case(name, code, mutate):
        o = copy.deepcopy(ov)
        mutate(o)
        res = validate(o, literals)
        cases.append({"case": name, "expects": code, "fired": any(e["code"] == code for e in res["errors"])})

    case("empty pool", "E-pool-empty", lambda o: o["draftPool"].update(entries=[]))
    case("pool = every action", "E-pool-all", lambda o: o["draftPool"].update(entries=[{"actionId": d["actionId"], "reason": "all of them"} for d in o["dispositions"]]))
    case("missing adaptationReason", "E-adapt-reason", lambda o: o["adaptedValues"].append({"actionId": o["dispositions"][0]["actionId"], "gameplayKey": "potency", "value": 1}))
    case("unknown gameplay key", "E-handler", lambda o: o["adaptedValues"].append({"actionId": o["dispositions"][0]["actionId"], "gameplayKey": "noSuchEngineKey", "value": 1, "adaptationReason": "self-test unknown key"}))
    case("missing disposition", "E-disp-missing", lambda o: o["dispositions"].pop())
    case("renamed action", "E-name", lambda o: o["dispositions"][0].update(name="wrong"))
    case("bracket gap", "E-bracket", lambda o: o["strategyBrackets"].pop(1))
    case("limited job", "E-job", lambda o: o.update(job="BLU"))
    return cases


def main(argv):
    files = [Path(a) for a in argv] or sorted(p for p in OVR.glob("*.json") if p.name != "schema.json")
    literals = engine_literals()
    report = {"schemaVersion": 1, "generatedBy": "tools/job_audit/_skilldefs_overrides.py",
              "schema": "data/jobs/generated/overrides/schema.json", "files": {}, "selfTest": []}
    sys.stdout.reconfigure(encoding="utf-8")
    rc = 0
    for f in files:
        ov = json.loads(f.read_text("utf-8"))
        res = validate(ov, literals)
        report["files"][str(f.relative_to(ROOT)).replace("\\", "/")] = res
        print(f.name, "errors", len(res["errors"]), "warnings", len(res["warnings"]), res.get("counts"))
        for e in res["errors"]:
            print("  E", e["code"], e["message"])
        for w in res["warnings"]:
            print("  W", w["code"], w["message"])
        if res["errors"]:
            rc = 1
        if not report["selfTest"]:
            report["selfTest"] = self_test(ov, literals)
    bad = [c for c in report["selfTest"] if not c["fired"]]
    print("self-test:", "ok" if not bad else f"FAILED {bad}")
    if bad:
        rc = 2
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=1), "utf-8")
    return rc


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
