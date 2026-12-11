"""Tables for notes.md, computed from the outputs (prints markdown to tables.md)."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, "derived-rotations.json"), encoding="utf-8"))
D = json.load(open(os.path.join(HERE, "guide-differences.json"), encoding="utf-8"))
C = json.load(open(os.path.join(HERE, "parse-coverage.json"), encoding="utf-8"))
T = json.load(open(os.path.join(HERE, "thm-casts-to-kill.json"), encoding="utf-8"))
out = []
P = out.append

P("## Fidelity per job (brackets)\n")
P("| job | brackets | simulated | partial | pps at top bracket | main gaps |")
P("|---|---|---|---|---|---|")
for job, J in R["jobs"].items():
    bs = J["brackets"]
    sim = sum(1 for b in bs if b["fidelity"].startswith("simulated"))
    par = len(bs) - sim
    gaps = {}
    for b in bs:
        for g in b["fidelity_gaps"]:
            gaps[g.split(" needs")[0].split(" requirement")[0].split(" involves")[0].split(" cost")[0]] = g
    top = "; ".join(list(gaps.values())[:3])
    P("| %s | %d | %d | %d | %s | %s |" % (job, len(bs), sim, par, (bs[-1]["metrics"]["party_pps_1t_engine_value"] if bs[-1]["fidelity"].startswith("simulated") else "withheld (partial)"), top[:300]))

from collections import Counter
P("\n## Differences vs guide specs (|delta| > 1%, verified against the guide source)\n")
P("Rows by status (guide-differences.json): " + ", ".join("%s %d" % kv for kv in Counter(d.get("status") for d in D).items()) + ". Only verified rows are listed; reasons in the next section.\n")
P("| job | levels | derived pps | guide pps | gain % | casts per 180 s, derived minus guide |")
P("|---|---|---|---|---|---|")
good = [d for d in D if d.get("status") == "verified"]
for d in good:
    P("| %s | %s-%s | %s | %s | %s | %s |" % (d["job"], d["levels"][0], d["levels"][1], d["derived_pps"], d["guide_pps"], d["gain_pct"],
                                       ", ".join("%s %+d" % kv for kv in sorted(d["delta_casts_180s"].items(), key=lambda kv: -abs(kv[1]))[:5])))
P("\n## Guide brackets the engine could not run faithfully\n")
P("| job | levels | reason |")
P("|---|---|---|")
seen = set()
for job, J in R["jobs"].items():
    for b in J["brackets"]:
        g = b["guide_comparison"] or {}
        if not g or g.get("runnable"):
            continue
        why = []
        if g.get("untranslatable_atoms"):
            why.append("atoms: " + "; ".join(sorted(set(a[:60] for a in g["untranslatable_atoms"]))[:4]))
        if g.get("engine_idle_seconds_180s"):
            why.append("engine idles %.0f s/180 s on the guide list" % g["engine_idle_seconds_180s"])
        if g.get("error"):
            why.append(g["error"][:80])
        key = (job, tuple(why))
        if key in seen:
            continue
        seen.add(key)
        P("| %s | %s-%s | %s |" % (job, b["level_min"], b["level_max"], " / ".join(why)[:300]))

P("\n## AoE breakpoints: derived vs guide\n")
P("| job | levels | derived aoe_min_targets | guide aoe_min_targets |")
P("|---|---|---|---|")
G = {}
for f in ("physical-dps", "tanks-healers", "casters"):
    p = os.path.join(HERE, "..", f, "rotations.json")
    if os.path.exists(p):
        G[f] = json.load(open(p, encoding="utf-8"))


def guide_amin(job, L):
    for f, d in G.items():
        J = d["jobs"].get(job) or d["jobs"].get({"LNC": "DRG", "PGL": "MNK", "ROG": "NIN", "ARC": "BRD"}.get(job, ""))
        if not J:
            continue
        if f == "casters":
            br = next((b for b in J["brackets"] if b["level_min"] <= L <= b["level_max"]), None)
            return J["rule_sets"][br["rule_set"]].get("aoe_min_targets") if br else None
        if f == "physical-dps":
            br = next((b for b in J["brackets"] if b["level_min"] <= L <= b["level_max"]), None)
            return br.get("aoe_min_targets") if br else None
        pl = J.get("per_level") or {}
        ks = [int(k) for k in pl if str(k).isdigit() and int(k) <= L]
        return pl[str(max(ks))].get("aoe_min_targets") if ks else None
    return None


for job, J in R["jobs"].items():
    for b in J["brackets"]:
        g = guide_amin(job, b["level_min"])
        if g is not None and b["aoe_min_targets"] is not None and g != b["aoe_min_targets"] and b["fidelity"].startswith("simulated"):
            P("| %s | %s-%s | %s | %s |" % (job, b["level_min"], b["level_max"], b["aoe_min_targets"], g))

P("\n## THM Lv1-15 casts per at-level field monster (mob HP = Mappy mode, T3)\n")
P("| Lv | mob HP | weapon (WD) | Blizzard dmg | first mob: casts / s | chain avg: casts / s per mob | first-mob sequence |")
P("|---|---|---|---|---|---|---|")
for r in T:
    if r["hpScale"] != 1.0:
        continue
    P("| %d | %s | %s (%s) | %s | %d / %.1f | %s / %s | %s |" % (r["level"], r["mobHP"], r["weapon"], r["WD"], r["blizzardDamage"], r["firstMob"]["casts"],
                                                       r["firstMob"]["seconds"], r["chainAverage"]["castsPerMob"], r["chainAverage"]["secondsPerMob"], " ".join(r["firstMob"]["sequence"])))
P("\nSensitivity (mob HP x1.5, typical weapon): " + ", ".join("Lv%d %d casts/%.1fs" % (r["level"], r["firstMob"]["casts"], r["firstMob"]["seconds"]) for r in T if r["hpScale"] == 1.5 and r["weapon"] == "typical"))
P("\n## Parse coverage\n")
t = C["totals"]
P("Actions %d, level brackets %d; brackets with an unread fragment: %d before -> %d after the derive regexes; traits %d, with unread text %d." % (
    t["actions"], t["brackets"], t["bracketsWithUnparsedBefore"], t["bracketsWithUnparsedAfter"], t["traits"], t["traitsWithUnparsedAfter"]))
P("Most frequent unread fragments: " + "; ".join("%s (%d)" % (s, n) for s, n in C["unparsedSamples"][:15]))
open(os.path.join(HERE, "tables.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
print("\n".join(out)[:6000])
