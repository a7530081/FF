"""Diff the generated TC skill definitions against the curated job catalogs.

Read-only over data/jobs/*.json and src/**. Writes evidence/jobs/skill-defs-compare.json.

For every catalog ability that names sourceActionIds, and for every job in its
jobIds, the generated record of that job is looked up (data/jobs/generated/<abbr>/
actions.json) and the catalog value is compared at the catalog's own level
(minPermanentLevel, else sourceUnlockLevel, else the sheet unlock level).

Classification of a differing field:
  documented-adaptation  the ability (adaptationReason / provenance / movementPolicy
                         text) or the catalog file's scope sentence names this field
                         or this action id for this kind of change;
  catalog-error          the generated value is high confidence (sheet or parsed-high)
                         and nothing documents the difference;
  unexplained            generated value missing / low confidence, or the field
                         semantics differ (e.g. melee Range -1 vs metres).
Gating: when the catalog grants a source action only to a job but the TC sheet
grants it to the base class (or at another level) it is reported as a gating
finding with the same classification rule.

Usage: python tools/job_audit/compare_skill_defs.py [--no-assert]
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GEN = ROOT / "data" / "jobs" / "generated"
CATALOGS = ["blackmage-v31.json", "archer-starter.json", "conjurer-starter.json",
            "marauder-starter.json", "job-promotions.json"]
OUT = ROOT / "evidence" / "jobs" / "skill-defs-compare.json"
ENGINE_DIRS = [ROOT / "src" / "Reimagined.Combat", ROOT / "src" / "Reimagined.Runs"]

# field -> keywords that, when present in a scope/provenance sentence, document an adaptation
FIELD_KEYWORDS = {
    "potency": ["potency", "威力"],
    "comboPotency": ["potency", "combo potency", "威力"],
    "dotPotency": ["potency", "dot", "威力"],
    "healPotency": ["heal", "potency", "恢復力"],
    "castSeconds": ["cast time", "hardcast", "cast", "詠唱"],
    "cooldownSeconds": ["recast", "cooldown"],
    "manaCost": ["mana cost", "mp cost", "mp"],
    "rangeMeters": ["range"],
    "radiusMeters": ["radius", "area"],
    "durationSeconds": ["duration"],
    "dotSeconds": ["duration", "dot"],
    "unlockLevel": ["earlier", "level", "granted", "grants", "at entry"],
    "gating": ["granted", "earlier", "promotion", "job quest"],
    "baseCharges": ["charges"],
}
TOLERANCE = 1e-6


def jload(p: Path):
    return json.loads(p.read_text("utf-8"))


def load_generated():
    idx = jload(GEN / "index.json")
    by_job, by_id = {}, defaultdict(list)
    for j in idx["jobs"]:
        abbr = j["abbr"]
        d = jload(GEN / abbr.lower() / "actions.json")
        recs = {r["id"]: r for r in d["actions"]}
        by_job[abbr] = recs
        for r in d["actions"]:
            by_id[r["id"]].append((abbr, r))
    return idx, by_job, by_id


def bracket_at(rec, level):
    br = rec["parsed"]["levelBrackets"]
    for b in br:
        if b["fromLevel"] <= level <= b["toLevel"]:
            return b
    return None


def val(b, key):
    if not b:
        return None, None
    v = b["values"].get(key)
    if v is None:
        return None, None
    return v.get("value"), v.get("confidence")


def duration_candidates(b, rec, dot=False):
    """(value, confidence, key) for durations that plausibly belong to the action."""
    if not b:
        return []
    out = []
    for k, v in b["values"].items():
        if not k.startswith("duration."):
            continue
        sub = k.split(".", 1)[1]
        if dot:
            granted = {g.get("name") for g in (rec.get("statuses") or {}).get("granted", [])}
            if sub in ("dot",) or "持續傷害" in sub:
                out.append((v.get("value"), v.get("confidence"), k))
            elif sub in granted:
                # duration of a granted status the text does not call a DoT: plausible, not proven
                out.append((v.get("value"), "medium", k + " (granted status, DoT not stated)"))
        else:
            if sub in ("unattached", rec["name"]) or (rec["sheet"].get("statusGainSelf") or {}).get("name") == sub:
                out.append((v.get("value"), v.get("confidence"), k))
    return out


def other_brackets(rec, key, cat_value, by_id, exclude_level):
    hits = []
    for abbr, r in by_id.get(rec["id"], []):
        for b in r["parsed"]["levelBrackets"]:
            if b["fromLevel"] <= exclude_level <= b["toLevel"] and abbr == rec["owner"]["abbr"]:
                continue
            v, _ = val(b, key)
            if v is not None and abs(float(v) - float(cat_value)) < TOLERANCE:
                hits.append({"job": abbr, "fromLevel": b["fromLevel"], "toLevel": b["toLevel"]})
    # dedupe
    seen, uniq = set(), []
    for h in hits:
        t = (h["job"], h["fromLevel"], h["toLevel"])
        if t not in seen:
            seen.add(t)
            uniq.append(h)
    return uniq


def _has_kw(text_lower, kws):
    for kw in kws:
        if kw.isascii():
            if re.search(rf"\b{re.escape(kw)}\b", text_lower):
                return True
        elif kw in text_lower:
            return True
    return False


def documentation_for(field, ability, scope_text):
    """Return the documenting sentence when the field difference is explained.

    Keywords match on word boundaries ('heal' does not match 'healer'); a blanket
    sentence such as 'rank bonuses are project balance values' documents only the
    fields it names."""
    kws = FIELD_KEYWORDS.get(field, [field.lower()])
    texts = []
    for k in ("adaptationReason", "provenance"):
        v = ability.get(k)
        if isinstance(v, str):
            texts.append((k, v))
        elif isinstance(v, dict):
            if field in v:
                return {"source": f"ability.{k}.{field}", "text": str(v[field])}
            texts.extend((f"{k}.{kk}", str(vv)) for kk, vv in v.items())
    mp = (ability.get("gameplay") or {}).get("movementPolicy")
    if isinstance(mp, str) and field in ("castSeconds",):
        texts.append(("gameplay.movementPolicy", mp))
    for src, t in texts:
        if _has_kw(t.lower(), kws):
            return {"source": f"ability.{src}", "text": t}
    if scope_text:
        ids = [str(i) for i in ability.get("sourceActionIds") or []]
        for sentence in re.split(r"(?<=\.)\s+", scope_text):
            sl = sentence.lower()
            if not _has_kw(sl, kws):
                continue
            # a scope sentence documents a value only when it names the action id,
            # or names the field as a project/local value (not a source claim)
            names_action = any(re.search(rf"\b{i}\b", sentence) for i in ids)
            # or names the ability itself (TC name, or the English id tail such as 'defiance' in mrd.defiance)
            tail = ability["id"].split(".")[-1].replace("_", " ")
            names_action = names_action or (ability.get("name") and ability["name"] in sentence) or \
                bool(re.search(rf"\b{re.escape(tail)}\b", sl))
            project_value = any(w in sl for w in ("project", "local adaptation", "adaptation", "balance value"))
            if names_action or project_value:
                return {"source": "catalog.scope", "text": sentence}
    return None


def classify(field, cat_value, gen_value, gen_conf, ability, scope_text, semantic_note=None):
    doc = documentation_for(field, ability, scope_text)
    if doc:
        return "documented-adaptation", doc
    if semantic_note:
        return "unexplained", {"reason": semantic_note}
    if gen_value is None:
        return "unexplained", {"reason": "generated value missing at this level"}
    if gen_conf not in ("high", "sheet"):
        return "unexplained", {"reason": f"generated value confidence {gen_conf}"}
    return "catalog-error", None


def load_traits():
    out = {}
    for p in GEN.glob("*/traits.json"):
        d = jload(p)
        out[p.parent.name.upper()] = d.get("traits", [])
    return out


def trait_value(traits, action_name, value, level):
    """A trait at or below `level` whose text names the action and states `value` seconds."""
    num = f"{value:g}"
    for t in traits:
        desc = t.get("description") or ""
        if isinstance(desc, dict):
            desc = desc.get("text") or ""
        tl = (t.get("sheet") or {}).get("level") or 0
        if action_name in desc and re.search(rf"(?<!\d){re.escape(num)}秒", desc) and tl <= level:
            return {"id": t["id"], "name": t["name"], "level": tl}
    return None


def engine_keys():
    lits = set()
    for d in ENGINE_DIRS:
        for p in d.rglob("*.cs"):
            lits.update(re.findall(r'"([A-Za-z][A-Za-z0-9]*)"', p.read_text("utf-8", errors="replace")))
    return lits


def main(argv):
    do_assert = "--no-assert" not in argv
    idx, by_job, by_id = load_generated()
    catalogs = {}
    for f in CATALOGS:
        p = ROOT / "data" / "jobs" / f
        catalogs[f] = jload(p)
    cat_by_id = {a["id"]: a for d in catalogs.values() for a in d.get("abilities", [])}
    traits_by_job = load_traits()
    job_defs = {}
    for d in catalogs.values():
        for jd in d.get("jobs", []):
            job_defs.setdefault(jd["id"], {}).update({k: v for k, v in jd.items() if v is not None})

    findings, compared = [], []
    stats = Counter()
    gameplay_keys = Counter()
    for f, d in catalogs.items():
        scope = d.get("scope") or ""
        for a in d.get("abilities", []):
            gp = a.get("gameplay") or {}
            gameplay_keys.update(gp.keys())
            src_ids = a.get("sourceActionIds") or []
            if not src_ids:
                stats["noSourceAction"] += 1
                continue
            for sid in src_ids:
                for job in a.get("jobIds") or []:
                    rec = by_job.get(job, {}).get(sid)
                    entry = {"catalog": f, "abilityId": a["id"], "job": job, "actionId": sid}
                    if rec is None:
                        owners = [(ab, r["sheet"]["unlockLevel"]) for ab, r in by_id.get(sid, [])]
                        entry["status"] = "not-in-generated-job"
                        entry["ownersInGenerated"] = owners
                        findings.append({**entry, "field": "membership", "catalog": f,
                                         "classification": "unexplained",
                                         "detail": {"reason": "action not a member of this job in TC sheets", "owners": owners}})
                        stats["notMember"] += 1
                        continue
                    sheet = rec["sheet"]
                    level = a.get("minPermanentLevel") or a.get("sourceUnlockLevel") or sheet["unlockLevel"] or 1
                    b = bracket_at(rec, level)
                    entry.update({"comparedAtLevel": level, "bracket": [b["fromLevel"], b["toLevel"]] if b else None,
                                  "generatedName": rec["name"], "owner": rec["owner"]["abbr"]})
                    rows = []

                    def add(field, cat_v, gen_v, gen_conf, gen_src, semantic=None, extra=None):
                        if cat_v is None:
                            return
                        same = gen_v is not None and not isinstance(cat_v, (str, bool)) and abs(float(cat_v) - float(gen_v)) < TOLERANCE
                        if isinstance(cat_v, str):
                            same = cat_v == gen_v
                        row = {"field": field, "catalog": cat_v, "generated": gen_v, "generatedConfidence": gen_conf,
                               "generatedSource": gen_src}
                        if extra:
                            row.update(extra)
                        if same and not semantic:
                            row["result"] = "match"
                            stats["match"] += 1
                        else:
                            cls, detail = classify(field, cat_v, gen_v, gen_conf, a, scope, semantic)
                            row["result"] = cls
                            if detail:
                                row["detail"] = detail
                            if gen_v is not None and not isinstance(cat_v, (str, bool)) and field.endswith("otency"):
                                ob = other_brackets(rec, field, cat_v, by_id, level)
                                if ob:
                                    row["catalogValueFoundIn"] = ob
                            stats[cls] += 1
                            findings.append({**entry, **row})
                        rows.append(row)

                    # identity
                    add("name", a.get("name"), rec["name"], "sheet", "Action.Name")
                    if a.get("sourceUnlockLevel") is not None:
                        add("unlockLevel", a["sourceUnlockLevel"], sheet["unlockLevel"], "sheet", "Action.ClassJobLevel")
                    if a.get("iconId") is not None:
                        add("iconId", a["iconId"], sheet["icon"]["id"] if sheet.get("icon") else None, "sheet", "Action.Icon")
                    # effective grant level vs sheet unlock level
                    jdef = job_defs.get(job, {})
                    if a["id"] in (jdef.get("requiredRoleAbilityIds") or []):
                        grant_lv, grant_src = jdef.get("promotionLevel") or 1, f"jobs[{job}].requiredRoleAbilityIds (granted on entry)"
                    elif a.get("minPermanentLevel") is not None:
                        grant_lv, grant_src = a["minPermanentLevel"], "minPermanentLevel"
                    else:
                        grant_lv, grant_src = a.get("sourceUnlockLevel"), "sourceUnlockLevel"
                    unlock = sheet["unlockLevel"]
                    if grant_lv is not None and unlock:
                        if grant_lv < unlock:
                            row = {"field": "grantLevel", "catalog": grant_lv, "generated": unlock, "generatedConfidence": "sheet",
                                   "generatedSource": "Action.ClassJobLevel", "catalogSource": grant_src}
                            cls, detail = classify("unlockLevel", grant_lv, unlock, "sheet", a, scope)
                            if cls == "catalog-error":
                                # the sheet level is certain, but an early grant can be a deliberate V3.1 kit choice:
                                # without a field-specific reason it is reported as unexplained, not as a proven error
                                cls, detail = "unexplained", {"reason": "early grant without adaptationReason or scope sentence; document it or align with the TC unlock"}
                            row["result"] = cls
                            if detail:
                                row["detail"] = detail
                            row["note"] = "catalog grants the action before the TC unlock level"
                            stats[cls] += 1
                            findings.append({**entry, **row})
                            rows.append(row)
                        else:
                            rows.append({"field": "grantLevel", "catalog": grant_lv, "generated": unlock, "catalogSource": grant_src,
                                         "result": "match" if grant_lv == unlock else "later-than-source",
                                         "note": None if grant_lv == unlock else "catalog grants at or after the TC unlock (promotion/curation gating)"})
                            stats["match" if grant_lv == unlock else "later-than-source"] += 1
                    # gating: catalog job vs TC owner
                    if not rec["owner"]["ownedByThisJob"] and rec["owner"].get("ownedByBaseClass"):
                        base = rec["owner"]["abbr"]
                        cat_jobs = set(a.get("jobIds") or [])
                        if base not in cat_jobs:
                            gating = {"field": "gating", "catalog": f"{job} Lv{level}", "generated": f"{base} Lv{sheet['unlockLevel']}",
                                      "generatedConfidence": "sheet", "generatedSource": "Action.ClassJob + ClassJobCategory"}
                            cls, detail = classify("gating", None, base, "sheet", a, scope)
                            gating["result"] = cls
                            if detail:
                                gating["detail"] = detail
                            gating["note"] = "TC grants the action to the base class; catalog restricts it to the job"
                            stats[cls] += 1
                            findings.append({**entry, **gating})
                            rows.append(gating)
                    # timing / cost / geometry
                    add("castSeconds", gp.get("castSeconds"), sheet["castSeconds"], "sheet", "Action.Cast100ms")
                    cd_map = gp.get("cooldownByPermanentLevel")
                    if isinstance(cd_map, dict):
                        for lv_s, cd in sorted(cd_map.items(), key=lambda kv: int(kv[0])):
                            lv = int(lv_s)
                            tr = trait_value(traits_by_job.get(job, []), rec["name"], cd, lv)
                            if tr:
                                rows.append({"field": f"cooldownSeconds@Lv{lv}", "catalog": cd, "generated": cd,
                                             "generatedConfidence": "parsed-high", "generatedSource": f"Trait {tr['id']} {tr['name']} (Lv{tr['level']}) text",
                                             "result": "match-via-trait"})
                                stats["match"] += 1
                            else:
                                add(f"cooldownSeconds@Lv{lv}", cd, sheet["recastSeconds"], "sheet", "Action.Recast100ms")
                    elif gp.get("cooldownSeconds") is not None:
                        if sheet["gcd"] and gp["cooldownSeconds"] > (sheet["recastSeconds"] or 0):
                            add("cooldownSeconds", gp["cooldownSeconds"], sheet["recastSeconds"], "sheet", "Action.Recast100ms",
                                semantic="sheet row is a GCD action (recast = GCD); catalog cooldown is a separate project lockout with no stated reason")
                        else:
                            tr = trait_value(traits_by_job.get(job, []), rec["name"], gp["cooldownSeconds"], level)
                            if tr and abs(gp["cooldownSeconds"] - sheet["recastSeconds"]) > TOLERANCE:
                                rows.append({"field": "cooldownSeconds", "catalog": gp["cooldownSeconds"], "generated": gp["cooldownSeconds"],
                                             "generatedConfidence": "parsed-high", "generatedSource": f"Trait {tr['id']} {tr['name']} (Lv{tr['level']}) text",
                                             "result": "match-via-trait"})
                                stats["match"] += 1
                            else:
                                add("cooldownSeconds", gp["cooldownSeconds"], sheet["recastSeconds"], "sheet", "Action.Recast100ms")
                    pc = sheet.get("primaryCost") or {}
                    if not pc or pc.get("type") not in (3, 4):
                        mp = 0  # no MP cost type on the row (other cost types are gauges/status requirements)
                    else:
                        mp = (pc.get("interpretation") or {}).get("amount")
                    add("manaCost", gp.get("manaCost"), mp, "sheet" if mp is not None else None, "Action.PrimaryCost (type 3 x100)")
                    rng = sheet["rangeMeters"]
                    if gp.get("rangeMeters") is not None:
                        if rng == -1:
                            rows.append({"field": "rangeMeters", "catalog": gp["rangeMeters"], "generated": "weapon range (-1)",
                                         "generatedConfidence": "sheet", "generatedSource": "Action.Range",
                                         "result": "consistent-inferred",
                                         "note": "Range -1 = the equipped weapon's auto-attack range; metres are not stored in the sheet"})
                            stats["consistent-inferred"] += 1
                        else:
                            add("rangeMeters", gp["rangeMeters"], rng, "sheet", "Action.Range")
                    if gp.get("radiusMeters") is not None:
                        r_cat = gp["radiusMeters"]
                        if sheet["effectRangeMeters"] != r_cat and b and re.search(rf"(?<!\d){int(r_cat)}米", b["text"] or ""):
                            rows.append({"field": "radiusMeters", "catalog": r_cat, "generated": r_cat, "generatedConfidence": "parsed-high",
                                         "generatedSource": f"description text '{int(r_cat)}米' (Action.EffectRange = {sheet['effectRangeMeters']})",
                                         "result": "match-description-text"})
                            stats["match"] += 1
                        else:
                            add("radiusMeters", r_cat, sheet["effectRangeMeters"], "sheet", "Action.EffectRange")
                    if gp.get("baseCharges") is not None:
                        add("baseCharges", gp["baseCharges"], sheet["maxCharges"], "sheet", "Action.MaxCharges")
                    if gp.get("comboAfter"):
                        prev = cat_by_id.get(gp["comboAfter"], {}).get("sourceActionIds") or []
                        cp = sheet.get("comboPredecessor") or {}
                        add("comboAfter", gp["comboAfter"], gp["comboAfter"] if cp.get("id") in prev else f"Action {cp.get('id')} {cp.get('name')}",
                            "sheet", "Action.ActionCombo")
                    # parsed values
                    for fld in ("potency", "comboPotency", "dotPotency", "healPotency"):
                        if gp.get(fld) is not None:
                            v, c = val(b, fld)
                            add(fld, gp[fld], v, c, f"description bracket Lv{b['fromLevel']}-{b['toLevel']}" if b else "no bracket")
                    if gp.get("dotSeconds") is not None:
                        cands = duration_candidates(b, rec, dot=True)
                        v, c, k = cands[0] if cands else (None, None, None)
                        add("dotSeconds", gp["dotSeconds"], v, c, k or "no DoT duration parsed")
                    if gp.get("durationSeconds") is not None:
                        cands = duration_candidates(b, rec)
                        match = [x for x in cands if x[0] == gp["durationSeconds"]]
                        v, c, k = (match or cands or [(None, None, None)])[0]
                        add("durationSeconds", gp["durationSeconds"], v, c, k or "no own-effect duration parsed")
                    entry["fields"] = rows
                    compared.append(entry)

    # engine-handler check
    lits = engine_keys()
    meta_keys = {"element", "role"}
    no_handler = sorted(k for k in gameplay_keys if k not in lits and k not in meta_keys)

    summary = Counter((x["result"], x["field"]) for x in findings)
    by_class = Counter(x["result"] for x in findings)
    result = {
        "schemaVersion": 1,
        "generatedBy": "tools/job_audit/compare_skill_defs.py",
        "catalogs": CATALOGS,
        "rules": {
            "level": "catalog minPermanentLevel, else sourceUnlockLevel, else the sheet unlock level",
            "documented-adaptation": "only when ability adaptationReason/provenance/movementPolicy or a catalog scope sentence names the field (and either the action id or calls it a project/adaptation value)",
            "catalog-error": "generated value is local-sheet or parsed-high and no documentation applies",
            "unexplained": "generated value missing or below high confidence, or semantics differ",
            "catalogValueFoundIn": "other brackets/jobs whose generated value equals the catalog value (e.g. a max-level value used at a low level)",
        },
        "counts": {"abilitiesWithoutSourceAction": stats["noSourceAction"], "comparedEntries": len(compared),
                   "fieldMatches": stats["match"], "findingsByClass": dict(by_class),
                   "findingsByClassAndField": {f"{c}|{fld}": n for (c, fld), n in sorted(summary.items())}},
        "findings": findings,
        "engineHandlerCheck": {
            "method": "catalog gameplay keys vs string literals in src/Reimagined.Combat/**/*.cs and src/Reimagined.Runs/**/*.cs (read-only grep; a literal is necessary, not sufficient, for a handler)",
            "catalogGameplayKeys": len(gameplay_keys),
            "keysWithoutLiteral": no_handler,
        },
        "compared": compared,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=1), "utf-8")

    sys.stdout.reconfigure(encoding="utf-8")
    print("compared", len(compared), "matches", stats["match"], dict(by_class))
    for x in findings:
        if x["result"] != "match":
            print(f"  {x['result']:22} {x['abilityId']:24} {x['job']:4} {x['field']:15} cat={x.get('catalog')} gen={x.get('generated')} "
                  f"{'found:' + str(x.get('catalogValueFoundIn')) if x.get('catalogValueFoundIn') else ''}")
    print("keys without engine literal:", no_handler)

    if do_assert:
        expected = [("mrd.heavy_swing", "potency"), ("mrd.maim", "potency"), ("mrd.maim", "comboPotency"),
                    ("war.storm_path", "potency"), ("war.storm_path", "comboPotency"), ("cnj.cure", "healPotency"),
                    ("whm.cure2", "gating"), ("war.storm_path", "gating")]
        bad = []
        for aid, fld in expected:
            hit = [x for x in findings if x["abilityId"] == aid and x["field"] == fld]
            if not hit or any(h["result"] != "catalog-error" for h in hit):
                bad.append((aid, fld, [h["result"] for h in hit]))
        # positive control for the documented-adaptation path: conjurer scope documents Action 120 one level earlier
        doc_hit = [x for x in findings if x["abilityId"] == "cnj.cure" and x["field"] == "grantLevel"]
        if not doc_hit or doc_hit[0]["result"] != "documented-adaptation":
            bad.append(("cnj.cure", "grantLevel", [h["result"] for h in doc_hit]))
        if bad:
            print("ASSERTION FAILED (known classifications not reproduced):", bad)
            return 2
        print("known-classification assertions: ok (8 catalog-error + 1 documented-adaptation)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
