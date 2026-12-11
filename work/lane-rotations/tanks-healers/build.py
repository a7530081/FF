"""Build rotations.json for the tanks-healers group from the earlier per-job research
(data/jobs/rotations/*.json), the TC job data (work/job_rotations/jobdata) and the generated
action parses (data/jobs/generated). Read-only on inputs; writes only beside this script."""
import json, sys, re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from ladders import LADDERS, T_COMMON, H_COMMON, HEAL

ROOT = Path("D:/Download/remake")
OUT = Path(__file__).parent
ROT = ROOT / "data/jobs/rotations"
JD = ROOT / "work/job_rotations/jobdata"
GEN = ROOT / "data/jobs/generated"

GROUP = [  # (key, rotation file, jobdata, generated dir, role, type)
    ("GLA", "gla", "GLA", "gla", "tank"), ("PLD", "pld", "PLD", "pld", "tank"),
    ("MRD", "mrd", "MRD", "mrd", "tank"), ("WAR", "war", "WAR", "war", "tank"),
    ("DRK", "drk", "DRK", "drk", "tank"), ("GNB", "gnb", "GNB", "gnb", "tank"),
    ("CNJ", "cnj", "CNJ", "cnj", "healer"), ("WHM", "whm", "WHM", "whm", "healer"),
    ("SCH", "sch", "SCH", "sch", "healer"),
    ("AST", "ast", "AST", "ast", "healer"), ("SGE", "sge", "SGE", "sge", "healer"),
]

SOLO = {
    "tank": {
        "structured": {"stance_on": True, "burst_min_target_ttk_s": 10, "mitigation_hp_pct_below": 50,
                       "invuln_hp_pct_below": 20, "self_heal_hp_pct_below": 60, "aoe_use_when_enemies_in_range": 2,
                       "ranged_pull_when_available": True, "interrupt_stun": "only if the caster is an elite/dangerous cast"},
        "text": ("Solo field (at-level monsters, nobody else to protect): keep the tank stance on; open with the ranged pull "
                 "action once unlocked, then fight in melee. Treat every action of the single-target list as DPS first; "
                 "enmity is irrelevant when alone. Use the short self mitigation (Rampart-class) only when HP < 50% or when "
                 "3+ monsters are attacking, the big self-heal/second mitigation when HP < 40%, and the invulnerability "
                 "only when HP < 20% (do not waste it on trash). Use the AoE combo when 2+ enemies are within range "
                 "(stay on single target below that). Fire the 60-120 s burst only on targets expected to live 10 s+, "
                 "otherwise save it for the next pull. Skip party-only actions (Shirk/party mitigation/Cover)."),
    },
    "healer": {
        "structured": {"dps_first": True, "heal_self_hp_pct_below": 55, "emergency_heal_hp_pct_below": 35,
                       "lucid_dreaming_mp_pct_below": 70, "aoe_dps_when_enemies_in_range": 3,
                       "raise": "not applicable solo", "shield_regen_precast": "before a 3+ monster pull only"},
        "text": ("Solo field: the healer is a caster DPS who heals itself. Run the damage rotation (DoT upkeep, filler, "
                 "burst when ready) and heal only when HP < 55% (oGCD/instant heals first, then the cheapest GCD heal; "
                 "HP < 35% use the strongest single heal). Keep regen/shield skills for 3+ monster pulls. Use Lucid "
                 "Dreaming when MP < 70%. Never cast a heal with a hard cast while standing in a mechanic-free field "
                 "if an instant exists; move instead of cancelling a DoT tick."),
    },
}
JOB_SOLO = {
    "PLD": "Solo: Clemency (Lv58) is the self-heal; Sheltron/Holy Sheltron + Rampart for packs; keep Oath Gauge for Sheltron only when HP < 60%.",
    "WAR": "Solo: Inner Release on any pull that lasts 10 s+; Bloodwhetting/Raw Intuition (Lv56+) and Thrill of Battle are the sustain; Equilibrium (Lv58) as the self-heal.",
    "DRK": "Solo: keep Grit/Blood Weapon active; The Blackest Night is the shield; Living Dead only as emergency invulnerability; Blood gauge is spent on Bloodspiller/Quietus, MP on Edge/Flood of Shadow (but hold 3000 MP for TBN if HP is dropping).",
    "GNB": "Solo: Camouflage/Aurora (Lv45+) as sustain; spend cartridges in Burst Strike/Gnashing Fang combos; no-mercy only on 10 s+ targets.",
    "WHM": "Solo: Stone/Glare line is the filler, Aero/Dia DoT upkeep; Cure II / Regen on yourself; Presence of Mind and Assize on cooldown.",
    "SCH": "Solo: the fairy (Eos/Selene) heals automatically; Bio/Biolysis/Biolysis DoT upkeep + Ruin/Broil filler; Physick/Adloquium only when HP < 55%; Aetherflow is spent on Energy Drain/Lustrate.",
    "AST": "Solo: Combust DoT upkeep + Malefic filler; draw/play cards only if Lv30+ and useful (self buff); Benefic when HP < 55%.",
    "SGE": "Solo: Dosis filler + Eukrasian Dosis upkeep; Kardia on self (Lv4); Eukrasian Prognosis/Diagnosis for pack pulls; Phlegma charges on cooldown.",
    "CNJ": "Solo: Stone filler + Aero DoT; Cure when HP < 55%.", "ACN": "Solo: Ruin filler + Bio DoT; Physick when HP < 55%; carbuncle/egi do not exist for the healer path.",
    "GLA": "Solo: Fast Blade combo; Rampart (Lv8) / Sentinel when HP < 50%.", "MRD": "Solo: Heavy Swing combo; Bloodbath/Thrill of Battle when HP < 50%.",
}


def rules_of(x):
    if x is None:
        return [], None
    if isinstance(x, list):
        return x, None
    return x.get("rules", []), x.get("threshold")


def conv_rule(r):
    do = r.get("do") or []
    cond = r.get("cond") or []
    e = {"id": r.get("id"), "action_id": do[0]["actionId"] if do else None,
         "name": do[0].get("name") if do else None, "en": do[0].get("en") if do else None,
         "condition": " AND ".join(cond) if cond else "always", "cond": cond, "when": r.get("when"),
         "basis": r.get("basis"), "sources": r.get("sources", [])}
    if len(do) > 1:
        e["alternatives"] = [d["actionId"] for d in do[1:]]
    if r.get("arithmetic"):
        e["arithmetic"] = r["arithmetic"]
    if r.get("note"):
        e["note"] = r["note"]
    return e


RAISE = {"CNJ": "復活", "WHM": "復活", "ACN": "復生", "SCH": "復生", "AST": "生辰", "SGE": "復甦"}
POLICY = {
 "tank": [
  "Trash pull (not boss, 3+ enemies attacking): stance on, AoE combo, use only the short mitigations (Rampart-class, then the class 30% tool) when HP < 70%/55%; never spend the invulnerability; party mitigation not used.",
  "Tankbuster (incoming.tankbuster on self): stack Rampart-class + the class 30% tool (+ small mitigation/heal-over-time); on cooldown overlap rotate so two different tools are active; a 40% tool (Lv92) alone is enough for ordinary busters.",
  "Raidwide: Reprisal-class (雪仇) + the class party mitigation; the tank does not heal the party.",
  "Invulnerability only for a lethal hit the other tools cannot cover or HP < 20% in a fight where a healer cannot save you; hold it 10 s ahead of the known hit.",
  "Enmity: keep the stance on, use AoE combos in packs, taunt (挑釁) only if another tank holds the target; Shirk (退避) only after a taunt swap/when the boss is switched.",
  "Interrupt (插言) on any interruptible cast of an elite/boss cast bar; stun (下踢) only on non-boss casters; never both on the same cast.",
 ],
 "healer": [
  "Heal priority: (1) raise a dead member with Swiftcast if no Swiftcast was spent in the last 60 s; (2) oGCD single/AoE heals when the damage is not an emergency; (3) regen/shield upkeep on the tank before pulls and bursts; (4) GCD heals only when the oGCD tools are on cooldown; (5) otherwise DPS filler.",
  "Do not cast a hard-cast heal if an instant heal exists and the target is below 35%; move first, heal second.",
  "AoE heal threshold: 3+ members below 70%; use stacking-regen skills (Medica-II/Helios-class) before the damage when the next raidwide is known.",
  "Esuna: only for debuffs that are dispellable and dangerous; never at the cost of a raise.",
  "MP: Lucid Dreaming below 70% MP, hard-cast DPS only if MP > 40%; at low MP use DoT + instant filler only.",
  "DPS when nobody needs healing: keep the DoT up (refresh <=3 s left), then the best Stone/Broil/Malefic/Dosis-class filler; burst on the 2-minute window.",
 ],
}


def is_gcd(a, g):
    if g:
        s = g["sheet"]
        return bool(s.get("gcd")) or s.get("additionalCooldownGroup") == 58
    return a.get("cdGroup") == 58


def ladder_for(key, role, acts_by_name, hi):
    spec = {}
    if role == "tank":
        for k, v in T_COMMON.items():
            spec[k] = list(v)
        for k, v in LADDERS.get(key, {}).items():
            spec.setdefault(k, [])
            spec[k] = spec[k] + list(v)
        if key in ("GLA", "MRD"):
            spec.pop("shirk", None)
    else:
        for k, v in H_COMMON.items():
            spec[k] = list(v)
        for k, v in HEAL.get(key, {}).items():
            spec[k] = (spec.get(k, [])) + list(v) if k != "raise" else list(v)
        if key not in ("CNJ", "ACN") and "raise" not in HEAL.get(key, {}):
            spec["raise"] = [(RAISE[key], "party.dead>=1 AND status.self:即刻詠唱 present, else cast after Swiftcast is ready", None)] + spec.get("raise", [])
        spec["raise"] = [(RAISE[key], "party.dead>=1 AND status.self:即刻詠唱 present (Swiftcast first)", None)] + [x for x in spec["raise"] if x[0] != RAISE[key]]
    out = {}
    for cat, entries in spec.items():
        owned = []
        for name, cond, repl in entries:
            a = acts_by_name.get(name)
            if not a or a["lv"] > hi:
                continue
            owned.append((name, cond, repl, a))
        names = {n for n, *_ in owned}
        lst = []
        for name, cond, repl, a in owned:
            if repl and repl in names and False:
                continue
            lst.append({"action_id": a["id"], "name": name, "level": a["lv"], "condition": cond,
                        "replaces": repl if repl in names else None})
        # drop base entries superseded by an owned upgrade
        sup = {e["replaces"] for e in lst if e["replaces"]}
        lst = [e for e in lst if e["name"] not in sup]
        if lst:
            out[cat] = lst
    return out


def derive_threshold(rules):
    best = None
    for r in rules:
        if any(re.search(r"enemies\.near\.target\(\d+\)<", c) for c in r.get("cond", [])):
            continue
        for c in r.get("cond", []):
            m = re.search(r"enemies\.near\.target\(\d+\)>=(\d+)", c)
            if m:
                n = int(m.group(1))
                best = n if best is None else min(best, n)
    return best


FIX = {("PLD", 3539): [(60, 21)], ("PLD", 25747): [(86, 29)]}


def fix_rules(key, hi, rules, lvl, acts):
    out = []
    for r in rules:
        aid = r.get("action_id")
        if aid is not None and lvl.get(aid, 0) > hi:
            for need, base in FIX.get((key, aid), []):
                if hi < need:
                    r["action_id_original"] = aid
                    r["action_id"] = base
                    r["name"] = acts[base]["name"] if base in acts else None
                    r["note"] = (r.get("note", "") + " [action id downgraded to the pre-upgrade action for this level range]").strip()
                    break
            else:
                r["inactive_in_bracket"] = f"action level {lvl[aid]} > bracket max {hi}"
        ids = [r.get("action_id")] + list(r.get("alternatives", []))[:0]
        for c in r.get("cond", []):
            m = re.match(r"(?:cooldown\.ready|charges):(\d+)", c)
            if m:
                ids.append(int(m.group(1)))
        lv = [lvl[i] for i in ids if i in lvl]
        m_lv = [int(x) for c in r.get("cond", []) for x in re.findall(r"level>=(\d+)", c)]
        r["min_level"] = max(lv + m_lv) if (lv or m_lv) else None
        out.append(r)
    return out


def main():
    out = {"schemaVersion": 1, "gameVersion": "TC 7.3 (client 2026.11.05)", "generatedFrom":
           ["data/jobs/rotations/*.json (earlier sourced research, 2026-12-04)",
            "work/job_rotations/jobdata (TC sheets)", "data/jobs/generated/*/actions.json (parsed potency)"],
           "conditionNotes": "cond[] uses the vocabulary of data/jobs/rotations/<job>.json conditionVocabulary; "
                             "condition is the same list joined with AND. MP = TC MP cost value x100.",
           "jobs": {}}
    for key, rf, jdn, gen, role in GROUP:
        rot = json.load(open(ROT / f"{rf}.json", encoding="utf-8"))
        jd = json.load(open(JD / f"{jdn}.json", encoding="utf-8"))
        gdata = {}
        inh = None if key == "SCH" else rot.get("inheritsClass")
        for g in {gen, (inh or gen).lower()}:
            gp = GEN / g / "actions.json"
            if gp.exists():
                for a in json.load(open(gp, encoding="utf-8"))["actions"]:
                    gdata.setdefault(a["id"], a)
        acts = {a["id"]: a for a in jd["actions"]}
        for gid, g in gdata.items():
            if gid in acts or g["name"].startswith("解除") or g["flags"].get("limitBreakTier") is not None or not (g["flags"].get("isPlayerAction", True) or g["flags"].get("conditionalOnly")):
                continue
            sh = g["sheet"]
            pc = sh.get("primaryCost") or {}
            lb = g["parsed"]["levelBrackets"]
            acts[gid] = {"id": gid, "lv": sh.get("unlockLevel") or 0, "name": g["name"], "cast": sh.get("castSeconds"),
                         "recast": sh.get("recastSeconds"), "range": sh.get("rangeMeters"), "eff": sh.get("effectRangeMeters"),
                         "castType": sh.get("castType"), "cdGroup": sh.get("cooldownGroup"), "maxCharges": sh.get("maxCharges"),
                         "role": g["flags"].get("roleAction"), "mpCostType": pc.get("type") if pc.get("type") == 3 else 0,
                         "mpCostVal": (pc.get("value") or 0) if pc.get("type") == 3 else 0,
                         "comboFrom": (sh.get("comboPredecessor") or {}).get("id"), "unlockLink": bool(sh.get("unlockLink")),
                         "gcd": sh.get("gcd"), "desc": (lb[0]["text"] if lb else ""), "hidden_followup": True}
        acts = {i: a for i, a in acts.items() if a["lv"] and a["lv"] > 0 or a.get("role")}
        traits = jd.get("traits", [])

        def action_entry(a, lvl):
            g = gdata.get(a["id"])
            potency = None
            if g:
                for b in g["parsed"]["levelBrackets"]:
                    if b["fromLevel"] <= lvl <= b["toLevel"]:
                        potency = {k: v["value"] for k, v in b["values"].items()}
                        break
            return {"id": a["id"], "name": a["name"], "level": a["lv"], "quest_locked": bool(a.get("unlockLink")),
                    "role_action": bool(a.get("role")), "hidden_followup": bool(a.get("hidden_followup")), "gcd": is_gcd(a, g), "cast_s": a.get("cast"),
                    "recast_s": a.get("recast"), "charges": a.get("maxCharges") or 1,
                    "mp": a["mpCostVal"] * 100 if a.get("mpCostType") == 3 else 0, "range_m": a.get("range"),
                    "aoe_radius_m": a.get("eff"), "cast_type": a.get("castType"),
                    "aoe_shape": (g or {}).get("inferred", {}).get("targetShape", {}).get("castTypeShape"),
                    "combo_from": a.get("comboFrom") or None, "cd_group": a.get("cdGroup"),
                    "potency_at_level": potency, "tooltip": (a.get("desc") or "")[:260]}

        brackets = []
        for b in rot["brackets"]:
            lo, hi = b["levelMin"], b["levelMax"]
            owned = [action_entry(a, hi) for a in sorted(acts.values(), key=lambda x: (x["lv"], x["id"])) if a["lv"] <= hi]
            aoe_rules, thr = rules_of(b.get("aoe"))
            meta = b.get("aoeMeta") or (b.get("aoe") if isinstance(b.get("aoe"), dict) else {}) or {}
            thr = thr or meta.get("threshold") or b.get("threshold")
            thr_src = "sheet-arithmetic" if thr else None
            if not thr:
                thr = derive_threshold(aoe_rules); thr_src = "derived-from-aoe-rule-conditions" if thr else None
            cv = lambda r: conv_rule(r)
            lvl_all = {i: x['lv'] for i, x in acts.items()}
            def cvl(rules):
                return fix_rules(key, hi, [conv_rule(r) for r in (rules or [])], lvl_all, acts)
            rd = b.get("roleDuties") or {}
            role_rules = {k: cvl(v) for k, v in rd.items()}
            role_rules["defensiveUtility"] = cvl(b.get("defensiveUtility", []))
            res = {"resource": cvl(b.get("resource", [])),
                   "upkeep": cvl(b.get("upkeep", [])),
                   "movement": cvl(b.get("movement", []))}
            by_name = {x["name"]: x for x in acts.values()}
            role_rules["ladder"] = ladder_for(key, role, by_name, hi)
            role_rules["policy"] = POLICY[role]
            gcd_ids = {x["id"] for x in owned if x["gcd"]}
            st = cvl(b.get("singleTarget", []))
            burst_rules = cvl(b.get("burst", []))
            full = burst_rules + res["upkeep"] + res["resource"] + [m for m in res["movement"]] + st
            seen = set()
            full2 = []
            for r in full:
                k = (r["action_id"], r["condition"])
                if k in seen or r["action_id"] is None or r.get("inactive_in_bracket"):
                    continue
                seen.add(k)
                r = dict(r); r["is_gcd"] = r["action_id"] in gcd_ids
                full2.append(r)
            brackets.append({
                "id": b["id"], "level_min": lo, "level_max": hi, "kit_change": b.get("kitChange"),
                "new_action_ids": [n["id"] for n in b.get("newActions", [])],
                "new_traits": [t["name"] for t in traits if lo <= t["lv"] <= hi],
                "actions": owned, "owned_action_ids": [x["id"] for x in owned],
                "st_priority": st, "st_priority_full_INF": full2,
                "aoe_priority": cvl(aoe_rules),
                "aoe_min_targets": thr, "aoe_min_targets_source": thr_src, "aoe_threshold_arithmetic": meta.get("thresholdArithmetic") or b.get("thresholdArithmetic"),
                "opener": cvl(b.get("opener")),
                "burst": burst_rules,
                "resources": res, "role_rules": role_rules,
                "solo_notes": SOLO[role]["text"] + " " + JOB_SOLO.get(key, ""),
                "solo_structured": SOLO[role]["structured"],
            })
        levels = {}
        for br in brackets:
            for lv in range(br["level_min"], br["level_max"] + 1):
                levels[str(lv)] = {"bracket": br["id"],
                                   "new_actions": [{"id": a["id"], "name": a["name"]} for a in br["actions"] if a["level"] == lv],
                                   "new_traits": [t["name"] for t in traits if t["lv"] == lv]}
        out["jobs"][key] = {"role": role, "kind": rot["kind"], "inherits_class": None if key == "SCH" else rot.get("inheritsClass"),
                            "names": rot["names"], "level_range": [brackets[0]["level_min"], brackets[-1]["level_max"]],
                            "patch_notes": rot.get("patchNotes"), "sources": rot["sources"],
                            "open_questions": rot.get("openQuestions", []), "levels": levels, "brackets": brackets}
    (OUT / "stage1.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("ok")


main()
