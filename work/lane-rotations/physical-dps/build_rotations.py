"""Build work/lane-rotations/physical-dps/rotations.json from existing project data.

T1 facts: data/jobs/generated/<job>/{actions,traits,statuses}.json (TC sheets, client 2026.11.05).
Priorities: data/jobs/rotations/<job>.json (coarse brackets, sourced/inferred/recall rules).
Re-splits the coarse brackets at every level where the kit changes (action unlock, potency/trait step,
replacement), filters rules by ownership at that level and flattens to {action_id, condition} entries.
Run: python -B build_rotations.py [maxlevel]   (utf-8 output)
"""
import json, re, sys
from pathlib import Path

ROOT = Path("D:/Download/remake")
GEN = ROOT / "data/jobs/generated"
ROT = ROOT / "data/jobs/rotations"
OUT = Path(__file__).parent
MAXLV = int(sys.argv[1]) if len(sys.argv) > 1 else 100

GROUPS = {"MNK": "PGL", "DRG": "LNC", "NIN": "ROG", "BRD": "ARC",
          "SAM": None, "RPR": None, "VPR": None, "MCH": None, "DNC": None}
INDEX = {j["abbr"]: j for j in json.load(open(GEN / "index.json", encoding="utf-8"))["jobs"]}


def jl(p):
    return json.load(open(p, encoding="utf-8"))


ROLE = {
    7541: ("Second Wind", {"solo": "in_combat && self.hp.pct<=55", "party": "in_combat && self.hp.pct<=40"}),
    7542: ("Bloodbath", {"solo": "in_combat && self.hp.pct<=75 && target.ttk>=10s", "party": "incoming.tankbuster && self.hp.pct<=70"}),
    7863: ("Leg Sweep", {"solo": "enemy.casting.interruptible && combat.in_melee_range", "party": "enemy.casting.interruptible && not target.boss"}),
    7549: ("Feint", {"solo": "target.boss && incoming.tankbuster", "party": "incoming.tankbuster && not party.cotank.present"}),
    7548: ("Arm's Length", {"solo": "enemies.near.target(5)>=3 && self.hp.pct<=70", "party": "incoming.knockback"}),
    7546: ("True North", {"solo": "positional.unreachable && charges:7546>=1 && target.boss && target.ttk>=30s", "party": "positional.unreachable && charges:7546>=1"}),
    7554: ("Leg Graze", {"solo": "optional: self.hp.pct<=60 && enemy.in_melee_of_me (kite)", "party": "never"}),
    7553: ("Foot Graze", {"solo": "optional: self.hp.pct<=60 && enemy.in_melee_of_me (bind)", "party": "never"}),
    7551: ("Head Graze", {"solo": "enemy.casting.interruptible", "party": "enemy.casting.interruptible && not target.boss"}),
    7557: ("Peloton", {"solo": "not in_combat && moving", "party": "not in_combat && moving"}),
}

SOLO = {
 "MNK": ["Facing: the monster faces the player when solo, so Snap Punch (flank) and Demolish (rear) positionals cannot be reached. Keep the same action (gauge/form decides) and accept -60 potency; spend True North (Lv50+) only vs boss-class targets with ttk>=30s.",
         "No party: Brotherhood buffs only self (+5%); from Lv88 its guaranteed self chakra is the real value. Press on cooldown if target.ttk>=20s.",
         "Riddle of Fire: press on cooldown when target.ttk>=20s; never hold it for a party window.",
         "AoE: packs of 3+ within 5y use the AoE form loop (aoe_min_targets); AoE Blitz only with 3+ targets."],
 "DRG": ["Positionals (rear/flank) unreachable solo; keep the combo (it builds gauge) and accept -60 potency.",
         "Lance Charge on cooldown if target.ttk>=20s; Battle Litany / Dragon Sight have no party value solo, press only if ttk>=20s.",
         "Jumps are oGCD damage plus gap-closers: use on cooldown while in melee range."],
 "NIN": ["Positionals unreachable solo; keep Aeolian Edge combo for Huton/Kazematoi and accept -60 potency.",
         "Ninjutsu: needs ~2s per mudra stationary; prefer Fuma Shuriken/Raiton for damage, Huton/Suiton only for their effect. Trick Attack/Kunai's Bane/Dokumori on cooldown if ttk>=15s.",
         "Ten Chi Jin, Meisui, Bunshin: on cooldown if ttk>=20s. Shukuchi closes gaps."],
 "SAM": ["Positionals unreachable solo; Kenki spenders (Shinten/Kyuten) at >=25/50 and never cap 100.",
         "Meikyo Shisui and Ikishoten on cooldown if ttk>=20s; Tsubame-gaeshi follows Midare Setsugekka as normal.",
         "Higanbana only on targets with ttk>=30s."],
 "RPR": ["Positionals (Gibbet flank / Gallows rear) unreachable solo; choose by Enhanced status as normal.",
         "Arcane Circle on cooldown if ttk>=20s (self buff only); Soul Slice/Gluttony on cooldown.",
         "Harpe is the ranged filler when out of melee reach."],
 "VPR": ["Positionals unreachable solo; combo choice follows buff state, accept -60 potency.",
         "Reawaken (Lv90) needs 50 Serpent Offering; start when ttk>=25s.",
         "Slither (Lv40ish) closes gaps."],
 "BRD": ["Songs and party buffs give no party value solo, but Repertoire / Soul Voice remain self value. For field fights with ttk<30s stay in Wanderer's Minuet (Lv52+); for long fights rotate WM->MB->AP.",
         "Raging Strikes on cooldown if ttk>=20s; Iron Jaws when shorter DoT <=7s; DoTs only on targets with ttk>=15s.",
         "Ranged physical: all GCDs instant, free movement. Peloton before travel."],
 "MCH": ["Hypercharge when Heat>=50 and ttk>=12s; Wildfire only if ttk>=10s; Automaton Queen when Battery>=50 and ttk>=15s.",
         "No party: Tactician has no solo value; Dismantle optional vs bosses.",
         "Ranged physical: free movement; Flamethrower only when stationary with 3+ targets."],
 "DNC": ["Closed Position needs a partner: skip it when solo. Standard Step/Technical Step still give Esprit and self buffs: Standard Finish on cooldown, Technical Step if ttk>=25s.",
         "Devilment and Flourish on cooldown when ttk>=20s; keep Feathers below 4.",
         "Dance steps need standing still: do not start when moving or ttk is short."],
}

PARTY_BURST = {
  "MNK": "Brotherhood (Lv70) + Riddle of Fire (Lv68) on the 2-minute window; Perfect Balance/Blitz inside.",
  "DRG": "Lance Charge + Battle Litany + Dragon Sight at 2:00; Life of the Dragon inside.",
  "NIN": "Mug/Dokumori + Trick Attack/Kunai's Bane at 2:00; Ten Chi Jin into Suiton before it; Bunshin inside.",
  "SAM": "Ikishoten inside the 2:00 window; Meikyo Shisui into Tsubame-gaeshi; Higanbana on cooldown.",
  "RPR": "Arcane Circle at 2:00 with Enshroud/Plentiful Harvest inside.",
  "VPR": "Serpent's Ire into Reawaken at 2:00; Vicewinder pairs before it.",
  "BRD": "Raging Strikes + Battle Voice + Radiant Finale at 2:00 in the Minuet phase; DoTs refreshed by Iron Jaws inside.",
  "MCH": "Wildfire inside Hypercharge at 2:00 with Reassembled Drill/Air Anchor/Chain Saw/Excavator; Queen at Battery 100.",
  "DNC": "Technical Step -> Technical Finish + Devilment at 2:00; Flourish rows; standard dance offset.",
}


def potency_at(a, lv):
    for b in a["parsed"]["levelBrackets"]:
        if b["fromLevel"] <= lv <= b["toLevel"]:
            v = b["values"].get("potency")
            return v["value"] if v else None
    return None


def clamp_note(s, n=420):
    return s if not s or len(s) <= n else s[:n - 1] + "..."


def build_job(abbr):
    cls = GROUPS[abbr]
    info = INDEX[abbr]
    start = info["startingLevel"] if cls is None else 1
    jobdir = abbr.lower()
    acts = jl(GEN / jobdir / "actions.json")["actions"]
    traits = jl(GEN / jobdir / "traits.json")["traits"]
    statuses = jl(GEN / jobdir / "statuses.json")["statuses"]
    status_ids = {}
    for s in statuses:
        status_ids.setdefault(s["name"], s["id"])
    byid = {a["id"]: a for a in acts}
    repl = {}
    for a in acts:
        for r in a["replacements"]["replaceAction"]:
            if r.get("typeMeaning") == "trait" and r.get("trait", {}).get("level"):
                repl.setdefault(r["base"]["id"], set()).add((r["trait"]["level"], r["replacement"]["id"]))
    jrot = jl(ROT / (jobdir + ".json"))
    crot = jl(ROT / (cls.lower() + ".json")) if cls else None
    coarse = []
    if crot:
        coarse += [b for b in crot["brackets"] if b["levelMin"] < 30]
    coarse += [b for b in jrot["brackets"] if b["levelMin"] >= (30 if cls else 1)]
    coarse.sort(key=lambda b: b["levelMin"])

    def coarse_for(lv):
        r = None
        for b in coarse:
            if b["levelMin"] <= lv <= b["levelMax"]:
                r = b
        if r is None:
            for b in coarse:
                if b["levelMin"] <= lv:
                    r = b
        return r or coarse[0]

    bp = {start}
    for b in coarse:
        if b["levelMin"] >= start:
            bp.add(b["levelMin"])
    for a in acts:
        lvl = a["sheet"]["unlockLevel"]
        if a["flags"].get("limitBreakTier") is None and lvl and lvl >= start and (a["flags"]["isPlayerAction"] or a["flags"].get("conditionalOnly")):
            bp.add(lvl)
        for b in a["parsed"]["levelBrackets"]:
            if b["fromLevel"] >= start and b["fromLevel"] > a["sheet"]["unlockLevel"]:
                bp.add(b["fromLevel"])
    for t in traits:
        l = t["sheet"].get("level")
        if l and l >= start:
            bp.add(l)
    for lst in repl.values():
        for l, _ in lst:
            if l >= start:
                bp.add(l)
    bps = sorted(l for l in bp if start <= l <= MAXLV)

    def owned_at(lv):
        out, sup = [], []
        sups = set()
        for base, lst in repl.items():
            for l, rid in lst:
                ru = (byid[rid]["sheet"]["unlockLevel"] if rid in byid else 0) or 0
                if l <= lv and rid in byid and 0 < ru <= lv and rid != base:
                    sups.add(base)
        for a in acts:
            s = a["sheet"]
            if a["flags"].get("limitBreakTier") is not None or not (a["flags"]["isPlayerAction"] or a["flags"].get("conditionalOnly")):
                continue
            if not s["unlockLevel"] or s["unlockLevel"] > lv:
                continue
            if a["id"] in sups:
                sup.append(a["id"])
                continue
            uq = s.get("unlockQuest")
            e = {"action_id": a["id"], "name_tc": a["name"], "level": s["unlockLevel"],
                 "quest_locked": bool(uq), "quest": ({"id": uq["id"], "name": uq["name"]} if uq else None),
                 "category": s["actionCategory"]["name"], "gcd": s["gcd"],
                 "cast_s": s["castSeconds"], "recast_s": s["recastSeconds"], "charges": s["maxCharges"] or None,
                 "range_m": s["rangeMeters"], "shape": a["inferred"]["targetShape"].get("castTypeShape"),
                 "effect_range_m": s["effectRangeMeters"], "role_action": a["flags"]["roleAction"],
                 "conditional_follow_up": bool(a["flags"].get("conditionalOnly")),
                 "potency": potency_at(a, lv)}
            out.append(e)
        return out, sorted(sup)

    def resolve_id(aid, lv, owned_ids):
        if aid in owned_ids:
            return aid, None
        if aid in repl:
            for l, rid in sorted(repl[aid]):
                if l <= lv and rid in owned_ids:
                    return rid, "remapped %s->%s" % (aid, rid)
        return None, None

    def cond_ok(conds, lv):
        for c in conds:
            m = re.match(r"^(?:not )?(?:combo\.last|cooldown\.ready|can_use|charges|cooldown\.remaining):(\d+)", c)
            if m:
                i = int(m.group(1))
                if i in byid and (byid[i]["sheet"]["unlockLevel"] or 0) > lv:
                    return False
        return True

    def norm_do(d, lv, owned_ids):
        """Return (action_id, sequence_ids|None, name, note); action_id None if not owned."""
        if "sequence" in d:  # NIN mudra chains: the produced ninjutsu is the action, the mudra ids are the sequence
            pid = d["produces"]["actionId"]
            seq = [x["actionId"] for x in d["sequence"]]
            for i in seq + [pid]:
                if i in byid and (byid[i]["sheet"]["unlockLevel"] or 0) > lv:
                    return None, None, d["produces"].get("name"), None
            return pid, seq, d["produces"].get("name"), None
        rid, note = resolve_id(d["actionId"], lv, owned_ids)
        return rid, None, d.get("name"), note

    def flatten(rules, lv, owned_ids, vio, section, bid):
        out, behav = [], []
        for r in rules or []:
            if not isinstance(r, dict):
                continue
            conds = r.get("cond") or []
            do = r.get("do") or []
            cond_s = " && ".join(conds) if conds else "true"
            names = [n for c in conds for n in re.findall(r"status\.(?:self|target):(\S+)", c)]
            sids = {n: status_ids[n] for n in names if n in status_ids}
            if not do:
                behav.append({"rule_id": r["id"], "condition": cond_s, "when": r.get("when"), "note": clamp_note(r.get("note")), "basis": r.get("basis")})
                continue
            if not cond_ok(conds, lv):
                vio.append({"bracket": bid, "rule": r["id"], "section": section, "issue": "condition cites action not yet unlocked; rule dropped"})
                continue
            seq = 0
            for d in do:
                rid, mseq, dname, note = norm_do(d, lv, owned_ids)
                if rid is None:
                    vio.append({"bracket": bid, "rule": r["id"], "section": section, "issue": "action %s not owned at Lv%d; entry dropped" % (dname, lv)})
                    continue
                if note:
                    vio.append({"bracket": bid, "rule": r["id"], "section": section, "issue": note, "fixed": True})
                out.append({"rule_id": r["id"], "alt_order": seq, "action_id": rid,
                            "name_tc": byid[rid]["name"] if rid in byid else dname,
                            **({"mudra_sequence": mseq} if mseq else {}),
                            "condition": cond_s, "status_ids": sids or None,
                            "basis": r.get("basis"), "when": r.get("when"), "note": clamp_note(r.get("note"))})
                seq += 1
        return out, behav

    def flatten_opener(rules, lv, owned_ids, vio, bid):
        steps = []
        for r in rules or []:
            if not isinstance(r, dict):
                continue
            cond_s = " && ".join(r.get("cond") or []) or "true"
            for d in r.get("do") or []:
                rid, mseq, dname, note = norm_do(d, lv, owned_ids)
                if rid is None:
                    vio.append({"bracket": bid, "rule": r["id"], "section": "opener", "issue": "action %s not owned at Lv%d; step skipped" % (dname, lv)})
                    continue
                if note:
                    vio.append({"bracket": bid, "rule": r["id"], "section": "opener", "issue": note, "fixed": True})
                steps.append({"rule_id": r["id"], "step": len(steps) + 1, "action_id": rid,
                              "name_tc": byid[rid]["name"] if rid in byid else dname,
                              **({"mudra_sequence": mseq} if mseq else {}),
                              "phase_condition": cond_s, "basis": r.get("basis")})
        return steps

    brackets, vio = [], []
    for i, lv in enumerate(bps):
        hi = (bps[i + 1] - 1) if i + 1 < len(bps) else MAXLV
        cb = coarse_for(lv)
        owned, sup = owned_at(lv)
        owned_ids = {e["action_id"] for e in owned}
        bid = "%s.L%d" % (abbr, lv)
        st, st_b = flatten(cb.get("singleTarget"), lv, owned_ids, vio, "singleTarget", bid)
        aoe_raw = cb.get("aoe")
        thr, aoe_rules, aoe_arith = None, [], None
        if isinstance(aoe_raw, dict):
            thr = aoe_raw.get("threshold")
            aoe_arith = aoe_raw.get("thresholdArithmetic")
            aoe_rules = aoe_raw.get("rules") or []
        elif isinstance(aoe_raw, list):
            aoe_rules = aoe_raw
        aoe, aoe_b = flatten(aoe_rules, lv, owned_ids, vio, "aoe", bid)
        if thr is None and aoe:
            ns = [int(m.group(1)) for e in aoe for m in re.finditer(r"enemies\.near\.target\(\d+(?:\.\d+)?\)>=(\d+)", e["condition"])]
            thr = min(ns) if ns else None
        opener = flatten_opener(cb.get("opener"), lv, owned_ids, vio, bid)
        burst, burst_b = flatten(cb.get("burst"), lv, owned_ids, vio, "burst", bid)
        resv, res_b = flatten(cb.get("resource"), lv, owned_ids, vio, "resource", bid)
        upk, upk_b = flatten(cb.get("upkeep"), lv, owned_ids, vio, "upkeep", bid)
        mov, mov_b = flatten(cb.get("movement"), lv, owned_ids, vio, "movement", bid)
        dfn, dfn_b = flatten(cb.get("defensiveUtility"), lv, owned_ids, vio, "defensiveUtility", bid)
        roles = []
        for e in owned:
            if e["role_action"] and e["action_id"] in ROLE:
                nm, th = ROLE[e["action_id"]]
                roles.append({"action_id": e["action_id"], "name_tc": e["name_tc"], "name_en": nm,
                              "condition_solo": th["solo"], "condition_party": th["party"],
                              "basis": "INF: thresholds chosen here; source rule was recall"})
        has_aoe_gcd = any(e["gcd"] and e["shape"] in ("circle", "cone", "line", "donut") and (e["potency"] or 0) > 0 for e in owned)
        flags = []
        if has_aoe_gcd and not aoe:
            flags.append("job owns an AoE GCD at this level but source bracket has no AoE rule")
        if not st:
            flags.append("no single-target priority entry survives ownership filtering")
        new_here = [e["name_tc"] for e in owned if e["level"] == lv]
        ob = {"id": bid, "level_min": lv, "level_max": hi, "source_bracket": cb["id"],
              "kit_change": (cb.get("kitChange") if cb["levelMin"] == lv else
                             "level step (source bracket %s): %s" % (cb["id"], ", ".join(new_here) if new_here else "potency/trait step")),
              "new_actions": [e["action_id"] for e in owned if e["level"] == lv],
              "actions": owned, "superseded_action_ids": sup,
              "st_priority": st, "aoe_priority": aoe, "aoe_min_targets": thr, "aoe_threshold_arithmetic": aoe_arith,
              "opener": opener, "burst": burst,
              "resources": {"rules": resv, "upkeep": upk, "movement": mov,
                            "behavior": st_b + aoe_b + burst_b + res_b + upk_b + mov_b},
              "role_rules": roles, "defensive_utility_source_rules": dfn,
              "party_burst_note": PARTY_BURST.get(abbr) if lv >= 50 else None,
              "solo_notes": SOLO[abbr], "flags": flags}
        brackets.append(ob)
    return {"job": abbr, "job_id": info["id"], "name_tc": info["name"], "name_en": info["nameEnglish"], "role": info["role"],
            "class": cls, "start_level": start, "job_quest_id": info["unlockQuestId"],
            "source_files": ["data/jobs/rotations/%s.json" % jobdir] + (["data/jobs/rotations/%s.json" % cls.lower()] if cls else []),
            "patch_notes": jrot.get("patchNotes"), "open_questions": jrot.get("openQuestions"),
            "sources": [{k: s.get(k) for k in ("id", "name", "url", "type", "patch", "fetchStatus")} for s in jrot["sources"]]
                       + ([{**{k: s.get(k) for k in ("id", "name", "url", "type", "patch", "fetchStatus")}, "of": cls} for s in crot["sources"]] if crot else []),
            "brackets": brackets, "validation_issues": vio}


def main():
    jobs = {}
    for abbr in GROUPS:
        jobs[abbr] = build_job(abbr)
        j = jobs[abbr]
        print(abbr, len(j["brackets"]), "brackets", len(j["validation_issues"]), "issues",
              sum(1 for b in j["brackets"] if b["flags"]), "flagged")
    data = {"schema": "physical-dps rotations v1", "client": "2026.11.05.0000.0000 (TC 7.3 era)", "max_level": MAXLV,
            "global_rules": {
              "weave": "max 2 oGCDs between GCDs; none inside the last 0.5s before the GCD is ready (anim lock 0.6s INF)",
              "priority_semantics": "iterate lists in order; first entry whose condition is true and whose action is owned and usable fires; entries sharing rule_id are alternatives (alt_order); unowned or quest-locked actions are skipped (fall through)",
              "condition_vocabulary": "engine vocabulary of src/Reimagined.Runs/Strategy.cs (see tools/job_audit/rotation_to_strategy.py); conditions joined by ' && '",
              "variants": "solo = at-level field monsters alone (monster faces player, no party buffs); party = dungeon/NPC party"},
            "jobs": jobs}
    with open(OUT / "rotations.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print("written", (OUT / "rotations.json").stat().st_size)


main()
