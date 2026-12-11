"""Corrected guide translation vs derived rotation (healers).  The stock translation (derive.guide_policy) disables entries with
atoms the engine cannot read (mp.pct, target.within, burst.window, card.held, cooldown.remaining) and turns 'target.boss' into an
unconditional DoT cast.  Here those atoms are mapped to engine atoms, then the guide is evaluated again.
python -B jobs-logs/healers-guidecheck.py   (reads derive-out/*.json, does not write)"""
import sys, os, re, json
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.dirname(HERE)
sys.path.insert(0, D)
import derive, sim
sim.PARTY_WINDOW["mult"] = 1.15


def fix(lst, K, job):
    out = []
    for e in lst:
        i = e["action_id"]
        if i not in K and i != 37019:
            continue
        cs = []
        for c in e["cond"]:
            m = re.match(r"mp\.pct(<=|<|>=|>)([0-9.]+)", c)
            if m:
                cs.append("mp%s%d" % (m.group(1), float(m.group(2)) * 100)); continue
            if c.startswith(("target.within", "burst.window", "card.held", "cooldown.remaining")):
                continue
            cs.append(c)
        if i != 37019 and not cs and K[i].dot:
            continue                         # 'target.boss' only: the guide's own DoT-absent entry follows
        if i == 37019:
            for cid in (37023, 37026):
                if cid in K:
                    out.append({"action_id": cid, "cond": []})
            continue
        out.append({"action_id": i, "cond": cs})
    return out


def main():
    rows = []
    for job, Ls in (("CNJ", (20,)), ("WHM", (30, 50, 70, 90, 100)), ("AST", (30, 50, 70, 90, 100)), ("SGE", (30, 50, 70, 90, 100))):
        d = json.load(open(os.path.join(D, "derive-out", job + ".json"), encoding="utf-8"))
        for L in Ls:
            b = next(x for x in d["brackets"] if x["level_min"] <= L <= x["level_max"])
            K, _ = sim.kit(job, L)
            gp = derive.guide_policy(job, L, K)
            G, O, bad, br = gp
            G2, O2 = fix(G, K, job), fix(O, K, job)
            r, unk, dis = derive.safe_eval(job, L, G2, O2, "party")
            raw = (b["guide"] or {}).get("party_pps")
            from collections import Counter
            cg = Counter(x[2] for x in r["log"])
            Gd = [dict(action_id=x["action_id"], cond=[c.replace("DOT-group:", "") for c in x["condition"].split(" && ") if c != "true"]) for x in b["st_priority"]]
            Od = [dict(action_id=x["action_id"], cond=[c for c in x["condition"].split(" && ") if c != "true"]) for x in b["ogcd_priority"]]
            rd = derive.evaluate(job, L, Gd, Od, "party")
            cd = Counter(x[2] for x in rd["log"])
            delta = {k: cd.get(k, 0) - cg.get(k, 0) for k in set(cg) | set(cd) if cd.get(k, 0) != cg.get(k, 0)}
            print("   heal/s guide %.1f derived %.1f; casts derived-minus-corrected-guide: %s" % (r["heal_ps"], b["heal_potency_ps"], delta))
            rows.append((job, L, b["party_pps_1t_180s"], raw, round(r["pps"], 2), round(r.get("idle", 0), 1), dis, unk))
            print("%s L%d derived %.1f | stock-guide %s | corrected-guide %.1f (idle %.1fs, disabled %d, unreadable %s) -> derived %+.1f%% vs corrected" % (
                job, L, b["party_pps_1t_180s"], raw, r["pps"], r.get("idle", 0), dis, unk, 100 * (b["party_pps_1t_180s"] / r["pps"] - 1)), flush=True)
    return rows


if __name__ == "__main__":
    main()
