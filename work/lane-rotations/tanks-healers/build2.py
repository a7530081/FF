"""Stage 2: resolve every rule at every single level using sheet upgrade chains
(trait ReplaceAction in data/jobs/generated/*/traits.json), build per-level rotations, an
action table with potency steps, role ladders and solo variants generated from owned actions.
Input stage1.json (build.py); output rotations.json."""
import json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from ladders import LADDERS, T_COMMON, H_COMMON, HEAL

HERE = Path(__file__).parent
GEN = Path("D:/Download/remake/data/jobs/generated")
st1 = json.load(open(HERE / "stage1.json", encoding="utf-8"))
RAISE = {"CNJ": "復活", "WHM": "復活", "SCH": "復生", "AST": "生辰", "SGE": "復甦"}

# Buttons that the client turns into another action while a status is up (not trait upgrades).
TRANSFORMS = {
    "WAR": [{"base": 3549, "variant": 16465, "requires_status": "原初的混沌", "from_level": 80, "note": "裂石飛環 button becomes 狂魂"},
            {"base": 3550, "variant": 16463, "requires_status": "原初的混沌", "from_level": 72, "note": "地毀人亡 becomes 混沌旋風"},
            {"base": 25753, "variant": 36925, "requires_status": "盡毀預備", "from_level": 100, "note": "蠻荒崩裂 becomes 盡毀"},
            {"base": 7389, "variant": 36924, "requires_status": "原初的怒震預備", "from_level": 96, "note": "原初的解放 becomes 原初的怒震"}],
    "AST": [{"base": 37019, "variant": 37023, "requires_status": "抽卡", "from_level": 30, "note": "出卡 buttons become the drawn card (see hidden_followup ids 37023-37028)"},
            {"base": 37022, "variant": 7444, "requires_status": "抽卡(王冠)", "from_level": 70, "note": "小奧秘卡 becomes 王冠之領主/王冠之貴婦 (7444/7445)"},
            {"base": 7439, "variant": 8324, "requires_status": "地星主宰", "from_level": 62, "note": "地星 re-press becomes 星體爆轟"}],
    "SCH": [{"base": 185, "variant": 37015, "requires_status": "熾天附體", "from_level": 100, "note": "鼓舞激勵之策 becomes 顯靈之章"},
            {"base": 37013, "variant": 37016, "requires_status": "熾天附體", "from_level": 100, "note": "意氣軒昂之策 becomes 降臨之章"}],
    "WHM": [{"base": 25862, "variant": 28509, "requires_status": "禮儀之鈴", "from_level": 90, "note": "bell follow-up"}],
}


def load_traits(dirs):
    out = []
    for d in dirs:
        p = GEN / d / "traits.json"
        if p.exists():
            out += json.load(open(p, encoding="utf-8"))["traits"]
    return out


def load_gen(dirs):
    g = {}
    for d in dirs:
        p = GEN / d / "actions.json"
        if p.exists():
            for a in json.load(open(p, encoding="utf-8"))["actions"]:
                g.setdefault(a["id"], a)
    return g


DIRS = {"PLD": ["pld", "gla"], "GLA": ["gla"], "WAR": ["war", "mrd"], "MRD": ["mrd"], "DRK": ["drk"], "GNB": ["gnb"],
        "CNJ": ["cnj"], "WHM": ["whm", "cnj"], "SCH": ["sch"], "AST": ["ast"], "SGE": ["sge"]}

SOLO_STRUCT = {
    "tank": {"stance_on": True, "burst_min_target_ttk_s": 10, "mitigation_hp_pct_below": 50, "invuln_hp_pct_below": 20,
             "self_heal_hp_pct_below": 60, "aoe_use_when_enemies_in_range": 2, "ranged_pull_when_available": True},
    "healer": {"dps_first": True, "heal_self_hp_pct_below": 55, "emergency_heal_hp_pct_below": 35,
               "lucid_dreaming_mp_pct_below": 70, "aoe_dps_when_enemies_in_range": 3, "raise": "not applicable solo"},
}
POLICY = {
 "tank": [
  "Trash pull (not boss, 3+ enemies attacking): stance on, AoE combo; use only the short self mitigations when HP < 70%/55%; never spend the invulnerability; party mitigation not used.",
  "Tankbuster on self: stack the short 20% tool and the 30%/40% tool (plus any small mitigation or heal-over-time); rotate so two different tools overlap.",
  "Raidwide: the enemy-debuff tool (雪仇) plus the class party mitigation.",
  "Invulnerability only for a lethal hit or HP < 20% in a fight the healer cannot rescue; use it about 1 s before a known lethal hit.",
  "Enmity: stance on, AoE in packs; taunt only if another tank holds the target; Shirk only after a taunt swap.",
  "Interrupt on interruptible casts of elites/bosses; stun only non-boss casters; never both on one cast."],
 "healer": [
  "Heal priority: raise (Swiftcast first) > oGCD single/AoE heals > regen/shield upkeep on the tank before busters > GCD heals > DPS filler.",
  "If an instant heal exists and the target is < 35%, use it instead of a hard cast.",
  "AoE heal when 3+ members are below 70%; use regen/shield AoE before a known raidwide.",
  "Esuna only for dispellable and dangerous debuffs and never ahead of a raise.",
  "Lucid Dreaming below 70% MP; hard-cast DPS only while MP > 40%.",
  "DPS when no heal is needed: DoT upkeep (refresh at <= 3 s), then the filler; burst on the 2-minute window."]}


def basic(cond):
    if cond == "always":
        return True
    return all(re.match(r"^(level>=\d+|enemies\.near\.[a-z]+\(\d+\)<\d+)$", c) for c in cond.split(" AND "))


def main():
    out = {"schemaVersion": 2, "gameVersion": "TC 7.3 (client 2026.11.05)", "generatedFrom": st1["generatedFrom"] + ["trait ReplaceAction chains (data/jobs/generated/*/traits.json)"],
           "conditionNotes": st1["conditionNotes"], "jobs": {}}
    report = []
    for key, J in st1["jobs"].items():
        role = J["role"]
        dirs = DIRS[key]
        gen = load_gen(dirs)
        traits = load_traits(dirs)
        # action table from the last bracket (all owned) -------------------------------
        table = {}
        for b in J["brackets"]:
            for a in b["actions"]:
                table.setdefault(a["id"], a)
        lvl = {i: a["level"] for i, a in table.items()}
        by_name = {a["name"]: a for a in table.values()}
        # upgrade chains --------------------------------------------------------------
        members = {}   # base -> [(level, id)]
        for t in traits:
            for u in t.get("replaceActionUpgrades", []):
                base, rep = u["base"]["id"], u["replacement"]["id"]
                members.setdefault(base, [(lvl.get(base, 1), base)])
                members[base].append((t["sheet"]["level"], rep))
                lvl.setdefault(rep, t["sheet"]["level"])
        chain_of = {}
        for base, lst in members.items():
            lst.sort()
            for _, i in lst:
                chain_of[i] = base

        def resolve(i, L):
            if i is None:
                return None
            if i in chain_of:
                c = [x for x in members[chain_of[i]] if x[0] <= L]
                return c[-1][1] if c else None
            if i in lvl:
                return i if lvl[i] <= L else None
            return i  # id unknown to the tables: leave

        # potency steps ----------------------------------------------------------------
        missing = []
        for i, a in table.items():
            g = gen.get(i)
            steps = []
            if g:
                for lb in g["parsed"]["levelBrackets"]:
                    v = {k: x["value"] for k, x in lb["values"].items()}
                    if v:
                        steps.append({"from": lb["fromLevel"], "to": lb["toLevel"], "values": v})
            a["potency_steps"] = steps
            a.pop("potency_at_level", None)
            txt = a.get("tooltip", "")
            if ("威力" in txt or "恢復力" in txt) and not steps:
                missing.append((i, a["name"]))
        report.append((key, "damage/heal actions without parsed potency", missing))

        # per-level resolution ---------------------------------------------------------
        def res_rule(r, L, secname):
            if r.get("action_id") is None:
                return None
            rid = resolve(r["action_id"], L)
            if rid is None:
                return None
            cond = []
            for c in r.get("cond", []):
                m = re.match(r"(cooldown\.ready|charges):(\d+)(.*)", c)
                if m:
                    rr = resolve(int(m.group(2)), L)
                    if rr is None:
                        return None
                    c = f"{m.group(1)}:{rr}{m.group(3)}"
                m2 = re.search(r"level>=(\d+)", c)
                if m2 and L < int(m2.group(1)):
                    return None
                cond.append(c)
            return {"rule": r.get("id"), "action_id": rid, "name": table[rid]["name"] if rid in table else r.get("name"),
                    "condition": " AND ".join(cond) if cond else "always", "is_gcd": bool(table.get(rid, {}).get("gcd")),
                    "basis": r.get("basis")}

        def dedupe(lst):
            seen, o = set(), []
            for r in lst:
                k = (r["action_id"], r["condition"])
                if r and k not in seen:
                    seen.add(k)
                    o.append(r)
            return o

        def ladder(L):
            spec = {}
            if role == "tank":
                for k, v in T_COMMON.items():
                    spec[k] = list(v)
                for k, v in LADDERS.get(key, {}).items():
                    spec[k] = spec.get(k, []) + list(v)
                if key in ("GLA", "MRD"):
                    spec.pop("shirk", None)
            else:
                for k, v in H_COMMON.items():
                    spec[k] = list(v)
                for k, v in HEAL.get(key, {}).items():
                    if k == "raise":
                        continue
                    spec[k] = spec.get(k, []) + list(v)
                sw = resolve(7561, L)
                spec["raise"] = ([(RAISE[key], "party.dead>=1 AND status.self:即刻詠唱 present", None)] if sw else
                                 [(RAISE[key], "party.dead>=1 AND not in_combat (hard cast, Swiftcast not yet owned)", None)]) + ([("即刻詠唱", "party.dead>=1 AND cooldown.ready", None)] if sw else [])
            res = {}
            for cat, entries in spec.items():
                lst, seen = [], set()
                for name, cond, _ in entries:
                    a = by_name.get(name)
                    if not a:
                        continue
                    rid = resolve(a["id"], L)
                    if rid is None or rid in seen:
                        continue
                    seen.add(rid)
                    lst.append({"action_id": rid, "name": table[rid]["name"] if rid in table else name, "level": lvl.get(rid), "condition": cond})
                if lst:
                    res[cat] = lst
            return res

        per_level = {}
        brk_of = {}
        for b in J["brackets"]:
            for L in range(b["level_min"], b["level_max"] + 1):
                brk_of[L] = b
        lo_all = J["brackets"][0]["level_min"]
        problems = []
        prev_always = []   # (L-independent) unconditional ST rules of earlier brackets, newest first
        for bi, b in enumerate(J["brackets"]):
            for L in range(b["level_min"], b["level_max"] + 1):
                st = dedupe([x for x in (res_rule(r, L, "st") for r in b["st_priority"]) if x])
                full = dedupe([x for x in (res_rule(r, L, "full") for r in b["st_priority_full_INF"]) if x and (x["is_gcd"] or "moving" not in x["condition"])])
                aoe = dedupe([x for x in (res_rule(r, L, "aoe") for r in b["aoe_priority"]) if x])
                burst = dedupe([x for x in (res_rule(r, L, "burst") for r in b["burst"]) if x])
                opener = dedupe([x for x in (res_rule(r, L, "opener") for r in b["opener"]) if x])
                resr = {k: dedupe([x for x in (res_rule(r, L, k) for r in v) if x]) for k, v in b["resources"].items()}
                # fallback: an unconditional GCD must exist
                if not any(x["is_gcd"] and basic(x["condition"]) for x in st):
                    fb = None
                    for pb in reversed(J["brackets"][:bi + 1]):
                        for r in reversed(pb["st_priority"]):
                            x = res_rule(r, L, "fb")
                            if x and x["is_gcd"] and basic(x["condition"]):
                                fb = dict(x, condition="always", synthetic_fallback=True)
                                break
                        if fb:
                            break
                    if fb:
                        st.append(fb)
                        full.append(fb)
                    else:
                        problems.append((key, L, "no unconditional ST GCD"))
                if not st:
                    problems.append((key, L, "empty ST"))
                owned = sorted({resolve(i, L) for i, a in table.items() if a["level"] <= L and resolve(i, L)} - {None})
                lad = ladder(L)
                solo = {"structured": SOLO_STRUCT[role], "self_mitigation": [x["action_id"] for c in ("mit_light",) for x in lad.get(c, [])],
                        "invuln": [x["action_id"] for x in lad.get("invuln", [])], "self_heal": [x["action_id"] for c in ("self_heal", "single_gcd", "single_ogcd", "regen") for x in lad.get(c, [])],
                        "pull": [x["action_id"] for x in lad.get("pull", [])], "burst": [x["action_id"] for x in burst if x["is_gcd"] is False][:4],
                        "aoe_when_enemies_ge": b.get("aoe_min_targets") or (3 if role == "healer" else 2),
                        "text": ("Solo field: fight with the single-target list; AoE list at the given enemy count; use self_mitigation only when HP is below the structured threshold, "
                                 "invuln only at the invuln threshold, self_heal when HP < threshold; burst only on targets with TTK >= 10 s; skip party-only actions (shirk/party mitigation/raise/regen on others)."
                                 if role == "tank" else
                                 "Solo field: run st (DoT + filler) as DPS; heal only yourself below the structured HP thresholds using the cheapest owned instant first; Lucid below 70% MP; no raise/party shields; AoE list only at 3+ enemies.")}
                per_level[str(L)] = {"bracket": b["id"], "owned_action_ids": owned,
                                     "new_actions": [{"id": a["id"], "name": a["name"], "role_action": a["role_action"]} for a in table.values() if a["level"] == L],
                                     "new_traits": [t["sheet"]["name"] if False else t["name"] for t in traits if t["sheet"]["level"] == L],
                                     "st_priority": st, "st_priority_full_INF": full, "aoe_priority": aoe,
                                     "aoe_min_targets": b.get("aoe_min_targets"), "opener": opener, "burst": burst, "resources": resr,
                                     "ladder": lad, "solo": solo}
        brackets = []
        for b in J["brackets"]:
            nb = {k: v for k, v in b.items() if k not in ("actions", "solo_notes", "solo_structured", "st_priority_full_INF")}
            nb["role_rules"] = {k: v for k, v in b["role_rules"].items() if k not in ("ladder", "policy")}
            nb["aoe_min_targets"], nb["aoe_min_targets_source"] = b["aoe_min_targets"], b.get("aoe_min_targets_source")
            brackets.append(nb)
        out["jobs"][key] = {"role": role, "kind": J["kind"], "inherits_class": J["inherits_class"], "names": J["names"],
                            "level_range": J["level_range"], "patch_notes": J["patch_notes"], "sources": J["sources"],
                            "open_questions": J["open_questions"], "transforms": [dict(t, basis="inferred from hidden-action names and levels in the sheet; requires_status text is INF") for t in TRANSFORMS.get(key, [])],
                            "upgrade_chains": {str(b): [{"level": l, "action_id": i} for l, i in m] for b, m in members.items()},
                            "policy": POLICY[role], "action_table": table, "per_level": per_level, "brackets_prose": brackets}
        report.append((key, "problems", problems))
    (HERE / "rotations.json").write_text(json.dumps(out, ensure_ascii=False, indent=0, separators=(",", ":")), encoding="utf-8")
    json.dump(report, open(HERE / "_report.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("ok")


main()
