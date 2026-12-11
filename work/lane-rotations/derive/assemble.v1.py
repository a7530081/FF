"""Merge derive-out/<JOB>.json into derived-rotations.json (shape follows
work/lane-rotations/physical-dps/rotations.json brackets: st_priority / aoe_priority entries
{action_id, name_tc, condition, basis}, aoe_min_targets, opener, burst, resources) and add a
per-bracket fidelity audit: which text mechanics the engine could NOT model at that level."""
import json, os, sys, glob
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from sim import kit, skills, costmap, NONGAUGE, Sim

ORDER = ["GLA", "PLD", "MRD", "WAR", "DRK", "GNB", "CNJ", "WHM", "SCH", "AST", "SGE", "PGL", "MNK", "LNC", "DRG", "ROG", "NIN",
         "SAM", "RPR", "VPR", "ARC", "BRD", "MCH", "DNC", "THM", "BLM", "ACN", "SMN", "RDM", "PCT"]


def audit(job, L):
    """Mechanics present in the owned kit that the engine cannot drive (fidelity gaps)."""
    if job in ("THM", "BLM"):
        return []
    K, tr = kit(job, L)
    granted = set()
    gains = set()
    for a in K.values():
        for g in a.grants:
            granted.add(g["name"])
        for b in a.buffs:
            granted.add(b["name"])
        for r, _ in a.gauge_gain:
            gains.add(r)
    gaps = []
    for a in K.values():
        if not (a.potency or a.dot or a.combo or a.buffs):
            continue
        for r in a.requires:
            t = r.get("type")
            if t == "statusPresent" and not any(r["status"].startswith(x) or x.startswith(r["status"]) for x in granted):
                gaps.append("%s needs status %s that no owned action grants in the text model" % (a.name, r["status"]))
            if t == "resourceAtLeast" and r["resource"] not in gains and not r["resource"].endswith("不足"):
                gaps.append("%s needs %s %s; no text-parsed gain source" % (a.name, r["resource"], r["amount"]))
            if t == "text":
                gaps.append("%s requirement not machine-read: %s" % (a.name, r.get("text")))
        if a.gauge_cost and a.gauge_cost[0] not in gains and not (a.gauge_cost[0] == "黑魔元"):
            gaps.append("%s costs %s %s (sheet cost column); no text-parsed gain source" % (a.name, a.gauge_cost[0], a.gauge_cost[1]))
        if a.req_status_cost and not any(a.req_status_cost.startswith(x) for x in granted):
            gaps.append("%s cost needs status %s (not granted in model)" % (a.name, a.req_status_cost))
        if "寵物" in a.text or "召喚" in a.text or "化身" in a.text or "小仙女" in a.text or "人偶" in a.text or "浮游砲塔" in a.text:
            gaps.append("%s involves a pet/summon (see lb-pets/pets.json); pet damage not simulated" % a.name)
    return sorted(set(gaps))


def resources(job, L):
    """Gauges used at this level: sheet cost column (T1) + text gain/spend (T1); cap rule INF."""
    if job in ("THM", "BLM"):
        return [{"resource": "MP", "source": "T1 cost column", "cap": 10000},
                {"resource": "AF/UI/UH/POLY/PARADOX/AS/TH/FS", "source": "blm.py aspect module (T1 trait/action text)"}]
    K, tr = kit(job, L)
    cm = costmap(job)
    out = {}
    for a in K.values():
        if a.mp:
            out.setdefault("MP", {"resource": "MP", "cap": 10000, "spenders": [], "gainers": [], "source": "T1 cost column"})["spenders"].append(a.name)
        if a.gauge_cost:
            r = a.gauge_cost[0]
            t = next((k for k, v in cm.items() if v == r), None)
            e = out.setdefault(r, {"resource": r, "spenders": [], "gainers": []})
            e["spenders"].append(a.name); e["sheetCostType"] = t
            e["name_source"] = "INF placeholder (unnamed sheet cost type)" if r.startswith("cost") else ("T1 resources.json" if t in cm else "INF")
        for r, amt in a.gauge_gain:
            out.setdefault(r, {"resource": r, "spenders": [], "gainers": []})["gainers"].append("%s +%s" % (a.name, amt))
        for r, amt in a.gauge_spend:
            out.setdefault(r, {"resource": r, "spenders": [], "gainers": []})["spenders"].append("%s -%s" % (a.name, amt))
    for r, e in out.items():
        if r == "MP":
            continue
        amts = [amt for a in K.values() for rr, amt in a.gauge_gain if rr == r]
        e["cap"] = 5 if r == "鬥氣" else (100 if any(x >= 5 for x in amts) else 3)
        e["cap_source"] = "INF (engine rule: 100 for percentage gauges, 3 for unit gauges)"
        e["modelled"] = bool(e["gainers"])
        e["spenders"] = sorted(set(e["spenders"])); e["gainers"] = sorted(set(e["gainers"]))
    return list(out.values())


def main():
    out = {"schema": "derived-rotations v1 (work/lane-rotations/derive)", "client": "TC 2026.11.05 (7.3)",
           "method": "skills.json (TC text model) -> deterministic simulator (sim.py, blm.py) -> first-improvement local search over text-derived candidate entries plus the translated guide entries (derive.py). See notes.md.",
           "global_rules": {"weave": "max 2 oGCDs per GCD; an oGCD needs 0.6 s before the next GCD (anim lock 0.6 s INF); hard casts leave 0.4 s at 2.0/2.5 so oGCDs go after instants or clip once if they waited > 1 GCD",
                            "priority_semantics": "first entry whose condition holds and whose action is owned and usable; usable already checks the text requirements (statuses, gauges, MP), so conditions only add the decision part",
                            "condition_vocabulary": "engine vocabulary used by work/lane-rotations/physical-dps (combo.last:id, combo.step.hitN, status.self:NAME present|absent|remaining<=N, status.target:NAME remaining<=N, gauge:NAME>=N, cooldown.ready:id, charges:id>=N, target.ttk>=N, enemies.near.target(5)>=N, mp>=N) plus THM/BLM gauges gauge:AF|UI|UH|POLY|POLYGAP|PARADOX|AS|TH(雲砧)|FS(火苗)|SW and afford:id (MP covers the cost under AF/UI rules)",
                            "variants": "st_priority = long party fight (positionals hit; 180 s, 1 target). solo_st_priority (only when different) = chain of 5 at-level field monsters facing the player (no positionals), monster HP in potency units (hp_conversion). aoe_priority optimised on the mean of 2-5 targets; aoe_min_targets = smallest n where it beats st_priority by >0.5%"},
           "jobs": {}}
    for job in ORDER:
        p = os.path.join(HERE, "derive-out", job + ".json")
        if not os.path.exists(p):
            continue
        d = json.load(open(p, encoding="utf-8"))
        rp = os.path.join(HERE, "derive-out", job + "-robust.json")
        if os.path.exists(rp):
            rob = {b["level_min"]: b for b in json.load(open(rp, encoding="utf-8"))["brackets"]}
            for i, b in enumerate(d["brackets"]):
                if b["level_min"] in rob:
                    nb = rob[b["level_min"]]
                    nb["fidelity"] = "simulated (aspect module; list chosen to be robust to the UI MP-restore INF: score = worse of the two orderings)"
                    d["brackets"][i] = nb
        J = {"job": job, "role": d["role"], "brackets": []}
        for b in d["brackets"]:
            gaps = audit(job, b["level_min"])
            fid = b["fidelity"]
            if fid == "generic":
                fid = "simulated (generic text model)" if not gaps else "partial"
            ogcd = b["ogcd_priority"]
            burst = [e for e in ogcd if e.get("why") and any("buffs [(" in w for w in e["why"])]
            nb = {"id": "%s.L%d" % (job, b["level_min"]), "level_min": b["level_min"], "level_max": b["level_max"],
                  "fidelity": fid, "fidelity_gaps": gaps, "owned_action_ids": b["owned_action_ids"],
                  "st_priority": [dict(e, basis="derived") for e in b["st_priority"]],
                  "ogcd_priority": [dict(e, basis="derived") for e in ogcd],
                  "solo_st_priority": b["solo_st_priority"], "solo_ogcd_priority": b["solo_ogcd_priority"],
                  "aoe_priority": [dict(e, basis="derived") for e in b["aoe_priority"]], "aoe_min_targets": b["aoe_min_targets"],
                  "opener": b["party_opening"], "burst": burst,
                  "metrics": {"party_potency_per_second_1t": b["party_pps_1t_180s"] if fid != "partial" else None,
                              "party_pps_1t_engine_value": b["party_pps_1t_180s"],
                              "aoe_table_pps": b["aoe_table"], "trait_multiplier": b["trait_multiplier"], "trait_haste_pct": b["trait_haste"],
                              "solo": b["solo"]},
                  "resources": resources(job, b["level_min"]), "hp_conversion": b["hp_conversion"], "guide_comparison": b["guide"]}
            J["brackets"].append(nb)
        out["jobs"][job] = J
    json.dump(out, open(os.path.join(HERE, "derived-rotations.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # summary of differences
    diffs = []
    for job, J in out["jobs"].items():
        for b in J["brackets"]:
            g = b["guide_comparison"] or {}
            gp = g.get("party_pps"); dp = b["metrics"]["party_pps_1t_engine_value"]
            if gp is not None and dp and abs(dp - gp) / max(dp, 1) > 0.01:
                diffs.append({"job": job, "levels": [b["level_min"], b["level_max"]], "derived_pps": dp, "guide_pps": gp,
                              "gain_pct": round(100 * (dp - gp) / max(gp, 1e-6), 1), "fidelity": b["fidelity"],
                              "guide_runnable": g.get("runnable"), "untranslatable": g.get("untranslatable_atoms"),
                              "delta_casts_180s": g.get("cast_count_delta_derived_minus_guide_180s"),
                              "guide_entries": g.get("guide_entries_for_changed_actions")})
    diffs.sort(key=lambda x: -abs(x["gain_pct"]))
    json.dump(diffs, open(os.path.join(HERE, "guide-differences.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(out["jobs"]), "jobs;", len(diffs), "brackets differ >1%")


if __name__ == "__main__":
    main()
