"""E28 kit-NIN builder: ROG 雙劍士 (ClassJob 29) Lv1-50 and NIN 忍者 (ClassJob 30) Lv30-100.

Every action id, name, level, quest, recast, cast, cost, range, charge and potency is read from the local sheet exports
(data/jobs/generated/{rog,nin}/actions.json + traits.json, written by tools/job_audit/build_skill_defs.py from the TC 7.3
Action/ActionTransient/Trait/TraitTransient sheets) or from the installed TC Status/Quest sheets (tools/job_audit/local_excel.py).
The base engine files are read from git HEAD (git show), so a writer editing the main tree does not change the output.
Hand-typed in this file: only the modelling choices (which engine keys express a rule, ASCII status/gauge ids, priority order).
Each such choice carries a label: INFERRED (rule read from tooltip wording), OPEN (no local source), web-informed (order only).

Usage: python -I -B -X utf8 build_kit.py <repo-root> <output-root> [--sheets <exd dir>]
Writes <output-root>/data/jobs/e28-kits/NIN/...
"""
from __future__ import annotations

import copy
import re
import hashlib
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(sys.argv[1]).resolve()
OUT = Path(sys.argv[2]).resolve()
SHEETS = Path(sys.argv[sys.argv.index("--sheets") + 1]) if "--sheets" in sys.argv else Path(
    r"D:\Download\FINAL FANTASY XIV TC\素材提取\named_tables\exd")
KIT = OUT / "data/jobs/e28-kits/NIN"
OVERLAY = KIT / "overlay"


def git_show(path: str) -> str:
    return subprocess.run(["git", "-C", str(REPO), "show", "HEAD:" + path], check=True, capture_output=True).stdout.decode("utf-8")


def head_json(path: str):
    return json.loads(git_show(path))


HEAD = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], check=True, capture_output=True).stdout.decode().strip()
GEN = {j: head_json(f"data/jobs/generated/{j}/actions.json") for j in ("rog", "nin")}
TRAITS = {j: head_json(f"data/jobs/generated/{j}/traits.json") for j in ("rog", "nin")}
ACT: dict[int, dict] = {}
for j in ("rog", "nin"):
    for a in GEN[j]["actions"]:
        ACT.setdefault(a["id"], a)

# ---- installed TC sheets: Status (name, description, Column7 = max stacks, INFERRED from 1954=5 / 2690=3 matching the tooltips) and Quest names
sys.path.insert(0, str(REPO / "tools/job_audit"))
import _skilldefs_sheets as S  # noqa: E402

status_sheet = S.load_raw(SHEETS, "Status")
quest_sheet = S.load_raw(SHEETS, "Quest")


def status_row(i: int) -> dict:
    r = status_sheet.rows[i]
    return {"statusId": i, "name": r["Column0"], "description": r["Column1"], "maxStacksColumn7": r["Column7"]}


def quest_id(q) -> int:
    return (q.get("id") or 0) if isinstance(q, dict) else (q or 0)


def quest_name(i) -> str:
    return quest_sheet.rows[quest_id(i)]["Column0"]


def sheet(aid: int) -> dict:
    return ACT[aid]["sheet"]


def brackets(aid: int) -> list[dict]:
    return ACT[aid]["parsed"]["levelBrackets"]


def value_at(aid: int, key: str, level: int):
    for b in brackets(aid):
        if b["fromLevel"] <= level <= b["toLevel"] and key in b["values"]:
            return b["values"][key]["value"]
    return None


def first_value(aid: int, key: str):
    for b in brackets(aid):
        if key in b["values"]:
            return b["values"][key]["value"]
    return None


def unlock(aid: int) -> tuple[int, int]:
    s = sheet(aid)
    return max(1, s["unlockLevel"]), s["unlockLink"] or 0


def range_m(aid: int) -> float:
    r = sheet(aid)["rangeMeters"]
    return 3 if r == -1 else r   # -1 = weapon auto-attack range; the existing ROG data uses 3 m (rogue-starter.json)


# ---------------------------------------------------------------- abilities (engine catalog entries)
# kind: ws (戰技, GCD), jutsu (ninjutsu GCD, mudra charges), ogcd, util (no damage oGCD)
MUDRA_PRESS = 0.5        # OPEN: per-mudra GCD lock; not in the local sheets (work/lane-rotations/derive/jobs/nin.py: task brief)
RAIJU = "raiju"          # 月影雷獸預備 as a 0-3 gauge (stacks of status 2690); its 30 s timer is not modelled (OPEN gap)
MELEE_CLEARS = {"clearsGauge": [RAIJU]}   # T1 2267 [90-100]「發動近身攻擊戰技會導致該效果消失」; melee = sheet range -1/0 (INFERRED)

A: list[dict] = []


def ability(aid_list, ident, kind, job, extra=None, tags=None, category="active", replaces=None, note=None, min_level=None):
    aid = aid_list[0]
    lvl, _ = unlock(aid)
    s = sheet(aid)
    g: dict = {"element": "physical", "castSeconds": s["castSeconds"]}
    if kind == "ws":
        g["weaponskill"] = True
    if kind in ("ogcd", "util"):
        g["ogcd"] = True
    if kind in ("ws", "ogcd", "jutsu"):
        p = first_value(aid, "potency")
        if p is not None:
            g["potency"] = p
    g["rangeMeters"] = range_m(aid)
    if kind in ("ogcd", "util") and s["recastSeconds"] > 0:
        g["cooldownSeconds"] = s["recastSeconds"]
    if extra:
        g.update(extra)
    entry = {"id": ident, "name": ACT[aid]["name"], "sourceActionIds": list(aid_list), "sourceUnlockLevel": lvl,
             "iconId": s["icon"]["id"], "minPermanentLevel": min_level or lvl, "category": category, "jobIds": [job],
             "familyId": "e28nin." + ident.split(".", 1)[1], "tags": tags or [], "gameplay": g}
    if replaces:
        entry["replaces"] = replaces
    if note:
        entry["e28Note"] = note
    A.append(entry)
    return entry


def jutsu(aid, ident, mudras: list[int], extra=None, note=None, charges=True):
    """A ninjutsu as one GCD: the mudra presses (OPEN 0.5 s each) + the ninjutsu row recast (sheet 1.5 s)."""
    s = sheet(aid)
    g = {"gcdSeconds": round(MUDRA_PRESS * len(mudras) + s["recastSeconds"], 3), "preservesCombo": s["preservesCombo"]}
    if charges:
        m = sheet(2259)
        g.update({"cooldownGroup": "nin.mudra", "maxCharges": m["maxCharges"], "cooldownSeconds": m["recastSeconds"]})
    eff = s["effectRangeMeters"]
    if s["castType"] == 2 and eff > 0:
        g["radiusMeters"] = eff
    if extra:
        g.update(extra)
    tags = ["ninjutsu", "magic"] if aid != 2265 else ["ninjutsu", "ranged"]
    return ability([aid] + mudras, ident, "jutsu", "NIN", g, tags, note=note)


TEN, CHI, JIN = 2259, 2261, 2263
ninki = lambda n: {"gaugeGain": {"ninki": n}}   # noqa: E731

# ROG class rows (jobIds ROG; NIN uses them through allowedSkillIds)
ability([2240], "rog.spinning_edge", "ws", "ROG", {**ninki(5), **MELEE_CLEARS}, ["physical", "melee", "combo", "weaponskill"])
ability([2242], "rog.gust_slash", "ws", "ROG", {**ninki(5), **MELEE_CLEARS, "comboAfter": "rog.spinning_edge",
                                                "comboPotency": first_value(2242, "comboPotency")}, ["physical", "melee", "combo", "weaponskill"])
ability([2247], "rog.throwing_dagger", "ws", "ROG", {**ninki(5), "preservesCombo": sheet(2247)["preservesCombo"], "filler": True},
        ["physical", "ranged", "weaponskill"])
ability([2248], "rog.mug", "ogcd", "ROG", {"applyStatus": {"sourceStatusId": 638, "id": "mug", "name": status_row(638)["name"],
                                                          "target": "target", "seconds": value_at(2248, "duration.受傷加重", 15),
                                                          "damageTakenMultiplier": 1.05}}, ["physical", "debuff"])
ability([2258], "rog.trick_attack", "ogcd", "ROG", {"positional": "rear", "positionalPotency": first_value(2258, "positionalPotency.rear"),
        "requiresStatus": "shadow_walker", "consumesStatus": "shadow_walker",
        "applyStatus": {"sourceStatusId": 3254, "id": "trick_attack", "name": status_row(3254)["name"], "target": "target",
                        "seconds": value_at(2258, "duration.攻其不備", 18), "damageTakenMultiplier": 1.10}},
        ["physical", "debuff"], note="T1 發動條件：隱遁. 隱遁 (Hide, out of combat) is not modelled; 忍隱 (status 3848 from 水遁/風遁) is the in-combat route. "
        "damageTakenMultiplier applies to every attacker, the TC status 3254 says only the player (INFERRED approximation).")
ability([2255], "rog.aeolian_edge", "ws", "ROG", {**ninki(5), **MELEE_CLEARS, "comboAfter": "rog.gust_slash",
        "comboPotency": first_value(2255, "comboPotency"), "positional": "rear", "positionalPotency": first_value(2255, "positionalPotency.rear"),
        "spendGaugeForPotency": {"kazematoi": 100}, "comboGaugeGainByLevel": {"ninki": {"78": 5, "84": 10}}},
        ["physical", "melee", "combo", "weaponskill"])
ability([2254], "rog.death_blossom", "ws", "ROG", {**ninki(5), **MELEE_CLEARS, "areaCenteredOnCaster": True,
                                                   "radiusMeters": sheet(2254)["effectRangeMeters"], "rangeMeters": 0},
        ["physical", "melee", "area", "weaponskill"])

# NIN job rows
ability([2246], "nin.assassinate", "ogcd", "NIN", None, ["physical", "melee"])
ability([3566], "nin.dream_within_a_dream", "ogcd", "NIN", {"potency": 3 * first_value(3566, "potency")}, ["physical", "melee"],
        category="evolution", replaces=["nin.assassinate"],
        note="T1 3566「連續3次物理攻擊 威力：180」: one engine hit of 3 x 180 (the engine has no multi-hit; INFERRED sum). Trait 515 (quest 67222) replaces 斷絕.")
jutsu(2265, "nin.fuma_shuriken", [TEN])
jutsu(2266, "nin.katon", [CHI, TEN])
jutsu(2267, "nin.raiton", [TEN, CHI], {"gaugeGainFromLevel": {"90": {RAIJU: 1}}})
jutsu(2268, "nin.hyoton", [TEN, JIN])
jutsu(2269, "nin.huton", [JIN, CHI, TEN], {"applyStatus": {"sourceStatusId": 3848, "id": "shadow_walker", "name": status_row(3848)["name"],
                                                           "target": "self", "seconds": value_at(2269, "duration.忍隱", 45)}})
jutsu(2271, "nin.suiton", [TEN, CHI, JIN], {"applyStatus": {"sourceStatusId": 3848, "id": "shadow_walker", "name": status_row(3848)["name"],
                                                            "target": "self", "seconds": value_at(2271, "duration.忍隱", 45)}})
# 活殺自在 variants: no mudra charge (T1 2264「無視...累積次數發動1次忍術」), need and consume the status
KASSATSU_USE = {"requiresStatus": "kassatsu", "consumesStatus": "kassatsu",
                "potencyMultiplierWithStatus": {"status": "kassatsu", "multiplier": 1.3}}   # T1 2264「在效果中發動的忍術威力提高30%」
ability([2264], "nin.kassatsu", "util", "NIN", {"applyStatus": {"sourceStatusId": 497, "id": "kassatsu", "name": status_row(497)["name"],
                                                                "target": "self", "seconds": value_at(2264, "duration.活殺自在", 50)}}, ["buff"])
jutsu(2267, "nin.kassatsu_raiton", [TEN, CHI], {**KASSATSU_USE, "gaugeGainFromLevel": {"90": {RAIJU: 1}}}, charges=False,
      note="雷遁之術 under 活殺自在 (Lv50-75 single-target Kassatsu use). sourceActionIds[1] = 活殺自在 2264.")
A[-1]["sourceActionIds"] = [2267, 2264, TEN, CHI]
A[-1]["minPermanentLevel"] = unlock(2264)[0]
jutsu(2266, "nin.kassatsu_katon", [CHI, TEN], KASSATSU_USE, charges=False)
A[-1]["sourceActionIds"] = [2266, 2264, CHI, TEN]
A[-1]["minPermanentLevel"] = unlock(2264)[0]
jutsu(16491, "nin.goka_mekkyaku", [CHI, TEN], KASSATSU_USE, charges=False)
A[-1]["sourceActionIds"] = [16491]
jutsu(16492, "nin.hyosho_ranryu", [TEN, JIN], KASSATSU_USE, charges=False)
A[-1]["sourceActionIds"] = [16492]
# 天地人: three ninjutsu in a row (T1 7403); steps are chained by two lane statuses (tcj_2/tcj_3, not TC rows)
ability([7403], "nin.ten_chi_jin", "util", "NIN", {"applyStatus": [
    {"sourceStatusId": 1186, "id": "ten_chi_jin", "name": status_row(1186)["name"], "target": "self", "seconds": value_at(7403, "duration.天地人", 70)},
    {"sourceStatusId": 3851, "id": "tenri_jindo_ready", "name": status_row(3851)["name"], "target": "self", "seconds": value_at(7403, "duration.天理人道預備", 100)}]},
    ["buff"])
TCJ = lambda req, nxt: {"requiresStatus": req, "consumesStatus": req, **(  # noqa: E731
    {"applyStatus": {"id": nxt, "name": status_row(1186)["name"], "target": "self", "seconds": 6}} if nxt else {})}
jutsu(2265, "nin.tcj_fuma_shuriken", [], {"requiresStatus": "ten_chi_jin", "applyStatus": {"id": "tcj_2", "name": status_row(1186)["name"], "target": "self", "seconds": 6}}, charges=False)
A[-1]["sourceActionIds"] = [2265, 7403]; A[-1]["minPermanentLevel"] = unlock(7403)[0]
jutsu(2267, "nin.tcj_raiton", [], {**TCJ("tcj_2", "tcj_3"), "gaugeGainFromLevel": {"90": {RAIJU: 1}}}, charges=False)
A[-1]["sourceActionIds"] = [2267, 7403]; A[-1]["minPermanentLevel"] = unlock(7403)[0]
jutsu(2271, "nin.tcj_suiton", [], {**TCJ("tcj_3", None), "applyStatus": [{"sourceStatusId": 3848, "id": "shadow_walker",
                                    "name": status_row(3848)["name"], "target": "self", "seconds": value_at(2271, "duration.忍隱", 45)},
                                    {"id": "tcj_done", "name": status_row(1186)["name"], "target": "self", "seconds": 6}]}, charges=False)
A[-1]["sourceActionIds"] = [2271, 7403]; A[-1]["minPermanentLevel"] = unlock(7403)[0]
ability([16488], "nin.hakke_mujinsatsu", "ws", "NIN", {**ninki(5), **MELEE_CLEARS, "comboAfter": "rog.death_blossom",
        "comboPotency": first_value(16488, "comboPotency"), "areaCenteredOnCaster": True, "radiusMeters": sheet(16488)["effectRangeMeters"],
        "rangeMeters": 0}, ["physical", "melee", "area", "combo", "weaponskill"])
ability([3563], "nin.armor_crush", "ws", "NIN", {**ninki(5), **MELEE_CLEARS, "comboAfter": "rog.gust_slash",
        "comboPotency": first_value(3563, "comboPotency"), "positional": "flank", "positionalPotency": first_value(3563, "positionalPotency.flank"),
        "comboGaugeGain": {"kazematoi": 2}, "comboGaugeGainByLevel": {"ninki": {"78": 5, "84": 10}}},
        ["physical", "melee", "combo", "weaponskill"])
FROG = {"cooldownGroup": "nin.frog", "gaugeCost": {"ninki": 50}}   # sheet CooldownGroup 1 shared by 7401/7402/36959/36960, cost type 27 = 50
ability([7401], "nin.hellfrog_medium", "ogcd", "NIN", {**FROG, "radiusMeters": sheet(7401)["effectRangeMeters"]}, ["magic", "area"])
ability([36957], "nin.dokumori", "ogcd", "NIN", {**ninki(40), "applyStatus": [
    {"sourceStatusId": 3849, "id": "dokumori", "name": status_row(3849)["name"], "target": "target", "seconds": value_at(36957, "duration.目標所受傷害提高5%", 66), "damageTakenMultiplier": 1.05},
    {"sourceStatusId": 3850, "id": "higi", "name": status_row(3850)["name"], "target": "self", "seconds": 30}]},
    ["physical", "debuff"], category="evolution", replaces=["rog.mug"],
    note="Trait 585 (Lv66) 奪取變為介毒之術. Cone (castType 3, 8 m) hits the main target only (engine gap). 秘技預備 is applied at every level; its users unlock at Lv96.")
ability([7402], "nin.bhavacakra", "ogcd", "NIN", {**FROG, "potencyInStatus": first_value(7402, "conditionalPotency.命水狀態中"),
        "potencyInStatusId": "meisui", "potencyInStatusFromLevel": 88}, ["magic"])
ability([16489], "nin.meisui", "util", "NIN", {"gaugeGainFromLevel": {str(unlock(16489)[0]): {"ninki": 50}}, "requiresStatus": "shadow_walker", "consumesStatus": "shadow_walker", "requiresCombat": True,
        "applyStatus": {"sourceStatusId": 2689, "id": "meisui", "name": status_row(2689)["name"], "target": "self", "seconds": value_at(16489, "duration.命水", 100)}},
        ["buff"], note="+50 忍氣 is carried by gaugeGainFromLevel so the generic gauge.generate planner (RoleRotation.cs PlanGaugeGenerator) does not spend 忍隱 before 攻其不備/百雷銃. 命水 status (Lv88+) is applied at every level; potencyInStatusFromLevel 88 keeps it inert below (T1 16489 [72-87] has no 命水 line).")
ability([16493], "nin.bunshin", "util", "NIN", {"gaugeCost": {"ninki": 50}, "applyStatus": [
    {"sourceStatusId": 1954, "id": "bunshin", "name": status_row(1954)["name"], "target": "self", "seconds": 30, "stacks": status_row(1954)["maxStacksColumn7"], "consumedBy": "weaponskill"},
    {"sourceStatusId": 2723, "id": "phantom_ready", "name": status_row(2723)["name"], "target": "self", "seconds": 45}]},
    ["buff"], note="Shadow hits (160/160/80 potency, +5 忍氣 each) are not modelled: the engine has no pet/shadow attack (gap). Stacks drop per weaponskill.")
ability([25774], "nin.phantom_kamaitachi", "ws", "NIN", {**ninki(10), "requiresStatus": "phantom_ready", "consumesStatus": "phantom_ready",
        "preservesCombo": sheet(25774)["preservesCombo"], "radiusMeters": 5}, ["magic", "ranged", "weaponskill"])
RAIJU_USE = {"requiresGauge": {RAIJU: 1}, "gaugeCost": {RAIJU: 1}}
ability([25777], "nin.forked_raiju", "ws", "NIN", {**ninki(5), **RAIJU_USE, "preservesCombo": sheet(25777)["preservesCombo"]}, ["magic", "weaponskill"],
        note="衝向目標 (gap closer) is not modelled; used only when the 牙 (melee) entry cannot reach.")
ability([25778], "nin.fleeting_raiju", "ws", "NIN", {**ninki(5), **RAIJU_USE, "preservesCombo": sheet(25778)["preservesCombo"]}, ["magic", "melee", "weaponskill"])
ability([36958], "nin.kunais_bane", "ogcd", "NIN", {"requiresStatus": "shadow_walker", "consumesStatus": "shadow_walker", "radiusMeters": sheet(36958)["effectRangeMeters"],
        "applyStatus": {"sourceStatusId": 3906, "id": "kunais_bane", "name": status_row(3906)["name"], "target": "target",
                        "seconds": value_at(36958, "duration.百雷銃", 92), "damageTakenMultiplier": 1.10}},
        ["physical", "area", "debuff"], category="evolution", replaces=["rog.trick_attack"])
HIGI = {"requiresStatus": "higi", "consumesStatus": "higi"}
ability([36959], "nin.deathfrog_medium", "ogcd", "NIN", {**FROG, **HIGI, "radiusMeters": sheet(36959)["effectRangeMeters"]}, ["magic", "area"])
ability([36960], "nin.zesho_meppo", "ogcd", "NIN", {**FROG, **HIGI, "potencyInStatus": first_value(36960, "conditionalPotency.命水狀態中"),
        "potencyInStatusId": "meisui", "potencyInStatusFromLevel": 96}, ["magic"])
ability([36961], "nin.tenri_jindo", "ogcd", "NIN", {"requiresStatus": "tenri_jindo_ready", "consumesStatus": "tenri_jindo_ready",
        "cooldownGroup": "nin.tenri", "radiusMeters": sheet(36961)["effectRangeMeters"]}, ["magic", "area"])

ABIL = {a["id"]: a for a in A}
# The engine recast check (JobData E-recast) compares cooldownSeconds with the sheet recast for single-source abilities; jutsu are multi-source.
for a in A:
    if a["gameplay"].get("cooldownGroup") in ("nin.frog", "nin.tenri"):
        a["gameplay"]["cooldownSeconds"] = sheet(a["sourceActionIds"][0])["recastSeconds"]
NEW_IDS = [a["id"] for a in A if a["id"] not in ("rog.spinning_edge", "rog.gust_slash", "rog.throwing_dagger", "rog.mug", "rog.aeolian_edge",
                                                 "rog.death_blossom", "nin.assassinate")]
ROG_IDS = [a["id"] for a in A if a["jobIds"] == ["ROG"]]
NIN_IDS = [a["id"] for a in A]

# ---------------------------------------------------------------- overlay: rogue-starter.json superset
rs = head_json("data/jobs/rogue-starter.json")
rs["scope"] = ("TC ClassJob 29 (ROG) and 30 (NIN), Lv1-100. E28 kit-NIN overlay (data/jobs/e28-kits/NIN/build_kit.py): every value from "
               "data/jobs/generated/{rog,nin} and the TC Status/Quest sheets; ninjutsu are one GCD each (mudra presses folded in).")
old = {a["id"]: a for a in rs["abilities"]}
for job in rs["jobs"]:
    roles = job["requiredRoleAbilityIds"]
    ids = ROG_IDS if job["id"] == "ROG" else NIN_IDS
    job["allowedSkillIds"] = ids + [r for r in roles if r not in ids]
merged = []
for a in A:
    if a["id"] in old:   # keep the existing record's identity fields; refresh gameplay from the sheet-driven build
        base = copy.deepcopy(old[a["id"]])
        base["gameplay"] = {**base["gameplay"], **a["gameplay"]}
        base["tags"] = sorted(set(base.get("tags", [])) | set(a["tags"]), key=(base.get("tags", []) + a["tags"]).index)
        for k in ("replaces", "category", "e28Note"):
            if k in a:
                base[k] = a[k]
        merged.append(base)
    else:
        merged.append(a)
rs["abilities"] = merged
(OVERLAY).mkdir(parents=True, exist_ok=True)


def dump(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


dump(OVERLAY / "rogue-starter.json", rs)

# ---------------------------------------------------------------- overlay: curated kits
BIND_KEYS = {"potency": "potency", "comboPotency": "comboPotency", "positionalPotency": None, "potencyInStatus": None}


def bindings(job: str):
    out = []
    for a in A:
        if job == "ROG" and a["jobIds"] != ["ROG"]:
            continue
        aid = a["sourceActionIds"][0]
        if a["id"] == "nin.dream_within_a_dream":
            continue   # potency is the INFERRED 3-hit sum, not a sheet bracket value
        keys = {}
        for gk in ("potency", "comboPotency"):
            if gk in a["gameplay"] and any(gk in b["values"] for b in brackets(aid)):
                keys[gk] = gk
        pos = a["gameplay"].get("positional")
        if pos and any(f"positionalPotency.{pos}" in b["values"] for b in brackets(aid)):
            keys["positionalPotency"] = f"positionalPotency.{pos}"
        if "potencyInStatus" in a["gameplay"]:
            keys["potencyInStatus"] = "conditionalPotency.命水狀態中"
        if keys:
            out.append({"abilityId": a["id"], "actionId": aid, "keys": keys})
    out.append({"abilityId": "melee.second_wind", "actionId": 7541, "keys": {"healPotency": "healPotency"}})
    return out


def trait(tid: int, job: str) -> dict:
    for t in TRAITS[job]["traits"]:
        if t["id"] == tid:
            return t
    raise KeyError(tid)


def project(ids):
    return [{"abilityId": i, "pool": False, "reason": "E28 kit-NIN original-kit ability (no draft): " + ABIL[i]["name"] + " from TC Action "
             + str(ABIL[i]["sourceActionIds"][0])} for i in ids]


POOL_ROG = {2240, 2242, 2247, 2248, 2255, 2254}
POOL_NIN = POOL_ROG | {2246}
for job, ids, pool in (("ROG", ROG_IDS, POOL_ROG), ("NIN", NIN_IDS, POOL_NIN)):
    kit = head_json(f"data/jobs/curated/{job.lower()}.kit.json")
    kit["projectAbilities"] = project([i for i in ids if not set(ABIL[i]["sourceActionIds"][:1]) & pool])
    kit["levelBindings"] = bindings(job)
    if job == "NIN":
        t584 = trait(584, "nin")
        kit["resources"] = [
            {"id": "ninki", "name": "忍氣", "maximum": 100, "unlockLevel": trait(165, "nin")["sheet"]["level"], "kind": "gauge",
             "source": "Trait 165 集氣法 Lv62 (first 忍氣 gain); cap 100 = work/lane-gauge-audit/data/gauge-rules.json ROG/NIN ninki cap (T1); costs Action 7401/7402/16493/36959/36960 cost type 27 value 50"},
            {"id": "kazematoi", "name": "風纏", "maximum": value_at(3563, "maxStacks.風纏", 54), "unlockLevel": unlock(3563)[0],
             "requiresAbility": "nin.armor_crush", "kind": "gauge", "source": "Action 3563 強甲破點突 [54-100]「連擊成功：2階風纏 最大階數：5階」; quest 67221 gate via the ability"},
            {"id": RAIJU, "name": status_row(2690)["name"], "maximum": status_row(2690)["maxStacksColumn7"], "unlockLevel": trait(441, "nin")["sheet"]["level"],
             "kind": "status-stacks", "source": "Status 2690 (Column7 3) / Trait 441 Lv90; the 30 s duration is OPEN in this engine model (a gauge has no timer)"}]
        kit["traits"] = [{"traitId": 584, "name": t584["name"], "level": t584["sheet"]["level"], "requiredQuestId": quest_id(t584["sheet"]["quest"]),
                          "effects": [{"tag": "weaponskill", "key": "gcdSeconds", "value": round(2.5 * 0.85, 4)}],
                          "note": "TC Trait 584「自動攻擊間隔、戰技與魔法的詠唱及冷卻時間縮短15%」: 2.5 s x 0.85 for 戰技 (ninjutsu are 能力 rows, unchanged). Auto-attack interval part OPEN."}]
    kit["e28"] = {"lane": "kit-NIN", "builtFrom": HEAD, "builder": "data/jobs/e28-kits/NIN/build_kit.py"}
    dump(OVERLAY / f"curated/{job.lower()}.kit.json", kit)

# curated NIN: trait potency raises on ROG-owned rows (the generated ROG tooltips show the class value only)
TRAIT_POT = {516: {2242: 120, 2255: 140}, 522: {2240: 220, 2242: 160, 2247: 200}, 661: {2240: 300, 2242: 240, 2255: 220}}
for job in ("ROG", "NIN"):
    cur = head_json(f"data/jobs/curated/{job.lower()}.json")
    implemented = {a["sourceActionIds"][0]: a["id"] for a in A if job == "NIN" or a["jobIds"] == ["ROG"]}
    for d in cur["dispositions"]:
        if d["actionId"] in implemented and d["disposition"] in ("keep", "not-applicable") and "not implemented" in d["reason"]:
            d["reason"] = f"E28 kit-NIN: implemented as {implemented[d['actionId']]} in the original kit (no draft)."
    if job == "NIN":
        adapted = []
        for tid, rows in TRAIT_POT.items():
            t = trait(tid, "nin")
            for aid, val in rows.items():
                assert f"{ACT[aid]['name']}的威力：{val}" in t["description"], (tid, aid, val)
                adapted.append({"actionId": aid, "gameplayKey": "potency", "fromLevel": t["sheet"]["level"], "value": val,
                                "adaptationReason": f"TC Trait {tid} {t['name']} (NIN Lv{t['sheet']['level']}):「{ACT[aid]['name']}的威力：{val}」; ROG tooltip rows show the class value"})
        cur["adaptedValues"] = sorted(adapted, key=lambda x: (x["actionId"], x["fromLevel"]))
    dump(OVERLAY / f"curated/{job.lower()}.json", cur)

# ---------------------------------------------------------------- spec rotations (priority lists, level-bracketed)
NOT_TCJ = "not status.self:ten_chi_jin"
TCJ_FIRST = ("not status.self:tcj_2", "not status.self:tcj_3", "not status.self:tcj_done")


def E(do, *when, basis="e28-kit"):
    return {"do": do, "when": list(when), "basis": basis}


def tricks(level):
    return "nin.kunais_bane" if level >= unlock(36958)[0] else "rog.trick_attack"


def spec_lists(job: str, L: int):
    """Priority lists at level L (web-informed order: The Balance basic guide, see STATUS.md); entries for unowned skills are dropped."""
    trick = tricks(L)
    st, aoe, og = [], [], []
    if job == "NIN":
        st += [E("nin.tcj_fuma_shuriken", *TCJ_FIRST), E("nin.tcj_raiton"), E("nin.tcj_suiton"),
               E("nin.hyosho_ranryu"), E("nin.kassatsu_raiton"),
               E("nin.suiton", "not status.self:shadow_walker", f"cooldown.remaining:{trick}<=10"),
               E("nin.suiton", "not status.self:shadow_walker", "cooldown.remaining:nin.meisui<=5", f"cooldown.remaining:{trick}>=25"),
               E("nin.raiton", f"status.target:{trick.split('.')[1]}"), E("nin.raiton", "charges:nin.raiton>=2"),
               E("nin.fuma_shuriken", f"status.target:{trick.split('.')[1]}"), E("nin.fuma_shuriken", "charges:nin.fuma_shuriken>=2"),
               E("nin.phantom_kamaitachi"), E("nin.fleeting_raiju")]
    ae_cond = ["combo.last:rog.gust_slash"] + (["gauge:kazematoi>=1"] if job == "NIN" and L >= unlock(3563)[0] else [])
    st += [E("rog.aeolian_edge", *ae_cond)]
    if job == "NIN":
        st += [E("nin.armor_crush", "combo.last:rog.gust_slash")]
    st += [E("rog.gust_slash", "combo.last:rog.spinning_edge"), E("rog.spinning_edge"), E("nin.forked_raiju"), E("rog.throwing_dagger")]
    if job == "NIN":
        aoe += [E("nin.tcj_fuma_shuriken", *TCJ_FIRST), E("nin.tcj_raiton"), E("nin.tcj_suiton"), E("nin.goka_mekkyaku"), E("nin.kassatsu_katon"),
                E("nin.huton", "not status.self:shadow_walker", f"cooldown.remaining:{trick}<=10"), E("nin.katon"), E("nin.phantom_kamaitachi"),
                E("nin.hakke_mujinsatsu", "combo.last:rog.death_blossom")]
    aoe += [E("rog.death_blossom")] + [e for e in st if e["do"] in ("rog.gust_slash", "rog.spinning_edge")]
    if job == "NIN":
        og += [E("nin.tenri_jindo", NOT_TCJ), E(trick, NOT_TCJ), E("nin.dokumori", NOT_TCJ), E("rog.mug", NOT_TCJ),
               E("nin.bunshin", NOT_TCJ, "gauge:ninki>=50"), E("nin.kassatsu", NOT_TCJ),
               E("nin.ten_chi_jin", "not status.self:kassatsu", "not status.self:shadow_walker", f"cooldown.remaining:{trick}>=20"),
               E("nin.meisui", NOT_TCJ, f"cooldown.remaining:{trick}>=20", "gauge:ninki<=50"),
               E("nin.deathfrog_medium", NOT_TCJ, "enemies.near.target(5)>=3"), E("nin.zesho_meppo", NOT_TCJ),
               E("nin.hellfrog_medium", NOT_TCJ, "enemies.near.target(5)>=3", "gauge:ninki>=50"),
               E("nin.bhavacakra", NOT_TCJ, "status.self:meisui"), E("nin.bhavacakra", NOT_TCJ, f"status.target:{trick.split('.')[1]}"),
               E("nin.bhavacakra", NOT_TCJ, "gauge:ninki>=90"),
               E("nin.dream_within_a_dream", NOT_TCJ), E("nin.assassinate", NOT_TCJ)]
    else:
        og += [E("rog.trick_attack"), E("rog.mug")]

    def owned(e):
        a = ABIL[e["do"]]
        if a["minPermanentLevel"] > L:
            return False
        if job == "ROG" and a["jobIds"] != ["ROG"]:
            return False
        if L >= unlock(36958)[0] and e["do"] == "rog.trick_attack" or L >= unlock(36957)[0] and e["do"] == "rog.mug":
            return False   # replaced (traits 586 / 585)
        if L >= unlock(3566)[0] and e["do"] == "nin.assassinate":
            return False   # replaced by 夢幻三段 (trait 515, quest 67222); the entry for 斷絕 stays below so a run without 67222 still uses 斷絕
        return True

    def clean(lst):
        out = []
        for e in lst:
            if not owned(e):
                continue
            e = copy.deepcopy(e)
            a = ABIL[e["do"]]
            e["action"] = a["sourceActionIds"][0]
            link = sheet(a["sourceActionIds"][0])["unlockLink"] or 0
            if link:
                e["questLock"] = link
            # an entry whose condition names a skill not owned at L is dropped (its cooldown/charges are meaningless)
            refs = [re.split(r"[<>=!]", w.split(":", 1)[1])[0] for w in e["when"] if ":nin." in w or ":rog." in w]
            if any(not owned({"do": r}) for r in refs):
                continue
            out.append(e)
        return out
    return clean(st), clean(aoe), clean(og)


def change_levels(job):
    lv = {1} if job == "ROG" else {30}
    for a in A:
        if job == "ROG" and a["jobIds"] != ["ROG"]:
            continue
        lv.add(a["minPermanentLevel"])
    lv |= {45, 54, 62, 78, 84, 88, 90, 92, 94, 96, 100} if job == "NIN" else set()
    return sorted(l for l in lv if (1 if job == "ROG" else 30) <= l <= 100)


QUEST_BY_ABILITY = {}
for a in A:
    link = sheet(a["sourceActionIds"][0])["unlockLink"] or 0
    QUEST_BY_ABILITY[a["id"]] = link


def spec(job: str):
    levels = change_levels(job)
    out = []
    for i, lo in enumerate(levels):
        hi = levels[i + 1] - 1 if i + 1 < len(levels) else 100
        st, aoe, og = spec_lists(job, lo)
        out.append({"fromLevel": lo, "toLevel": hi, "source": f"data/jobs/e28-kits/NIN/build_kit.py ({HEAD[:8]})",
                    "fidelity": "e28 kit-NIN: owned TC kit, web-informed priority order (The Balance NIN basic guide); values from local sheets",
                    "fidelityGaps": GAPS_SHORT, "aoeMinTargets": 3 if any(e["do"] != "rog.spinning_edge" for e in aoe) else None,
                    "st": st, "solo": None, "ogcd": og, "soloOgcd": None, "aoe": aoe})
    if job == "ROG":
        # ROG Lv51-100 does not exist in TC (the class stops at 50); the bracket keeps the Lv50 lists so a shared track never has a hole.
        pass
    return {"schemaVersion": 1, "job": job, "rule": "e22-spec-rotation-v1", "note": "Generated by data/jobs/e28-kits/NIN/build_kit.py; do not edit by hand.",
            "brackets": out}


GAPS_SHORT = ["mudra presses folded into one GCD (0.5 s per press OPEN)", "隱遁 out-of-combat start not modelled", "分身術 shadow hits",
              "土遁之術 ground zone", "cone/self positional detail", "月影雷獸預備 30 s timer"]
dump(OVERLAY / "spec-rotations/rog.json", spec("ROG"))
dump(OVERLAY / "spec-rotations/nin.json", spec("NIN"))

# ---------------------------------------------------------------- kit table (the complete owned kit per level)
ROLE = {7541, 7863, 7542, 7549, 7548, 7546}
modelled = {}
for a in A:
    modelled.setdefault(a["sourceActionIds"][0], []).append(a["id"])
modelled.setdefault(7541, []).append("melee.second_wind")
modelled.setdefault(7863, []).append("melee.leg_sweep")
NOT_MODELLED = {2241: "殘影 barrier (no shield action in this lane; defensive, outside the damage rotation)",
                2245: "隱遁 needs 非戰鬥狀態; the rules host fights start in combat (gap: out-of-combat pre-pull)",
                7542: "role action 浴血 not in the catalog (melee role set lives in pugilist-starter.json, shared)",
                7549: "role action 牽制 not in the catalog", 7548: "role action 親疏自行 not in the catalog",
                7546: "role action 真北 not in the catalog (positionals need it)", 2262: "縮地 ground-target movement (engine gap)",
                2270: "土遁之術 ground zone (engine gap)", 2260: "忍術 button (folded into each ninjutsu ability)",
                2272: "通靈之術 failed-ninjutsu result (bunny); the folded model never fails",
                TEN: "天之印 press (folded)", CHI: "地之印 press (folded)", JIN: "人之印 press (folded)"}
actions = []
for aid, a in sorted(ACT.items(), key=lambda kv: (kv[1]["sheet"]["unlockLevel"], kv[0])):
    if a["flags"]["limitBreakTier"]:
        continue
    s = a["sheet"]
    owner = a["owner"]["abbr"] or ("role" if a["flags"]["roleAction"] else "NIN-conditional")
    actions.append({"actionId": aid, "name": a["name"], "owner": owner, "classJobId": a["owner"]["classJobId"],
                    "unlockLevel": s["unlockLevel"], "unlockQuest": ({"questId": s["unlockLink"], "name": quest_name(s["unlockLink"])} if s["unlockLink"] else None),
                    "category": s["actionCategory"]["name"], "gcd": s["gcd"], "castSeconds": s["castSeconds"], "recastSeconds": s["recastSeconds"],
                    "cooldownGroup": s["cooldownGroup"], "additionalCooldownGroup": s["additionalCooldownGroup"], "maxCharges": s["maxCharges"],
                    "primaryCost": s["primaryCost"], "rangeMeters": s["rangeMeters"], "effectRangeMeters": s["effectRangeMeters"], "castType": s["castType"],
                    "comboPredecessor": s["comboPredecessor"]["id"] if s["comboPredecessor"] else None, "preservesCombo": s["preservesCombo"],
                    "conditionalOnly": a["flags"]["conditionalOnly"], "roleAction": a["flags"]["roleAction"],
                    "tooltipBrackets": [{"fromLevel": b["fromLevel"], "toLevel": b["toLevel"], "values": {k: v["value"] for k, v in b["values"].items()}} for b in brackets(aid)],
                    "engineAbilities": modelled.get(aid, []), "notModelled": NOT_MODELLED.get(aid)})
traits_out = []
for j in ("rog", "nin"):
    for t in TRAITS[j]["traits"]:
        traits_out.append({"job": j.upper(), "traitId": t["id"], "name": t["name"], "level": t["sheet"]["level"], "classJobId": t["sheet"]["classJobId"],
                           "quest": ({"questId": quest_id(t["sheet"]["quest"]), "name": quest_name(t["sheet"]["quest"])} if t["sheet"]["quest"] else None),
                           "description": t["description"]})
STATUS_IDS = [496, 497, 507, 614, 638, 1186, 1316, 1954, 2011, 2014, 2689, 2690, 2723, 3183, 3184, 3186, 3187, 3254, 3848, 3849, 3850, 3851, 3906, 4303, 4304]


def owned_at(job: str, level: int):
    rows = []
    for x in actions:
        cj = x["classJobId"]
        ok_job = cj in (29, -1) or (job == "NIN" and cj in (30, 0))
        if not ok_job or x["unlockLevel"] > level or x["unlockLevel"] == 0:
            continue
        if job == "ROG" and x["owner"] not in ("ROG", "role"):
            continue
        rows.append({"actionId": x["actionId"], "name": x["name"], "questId": x["unlockQuest"]["questId"] if x["unlockQuest"] else 0})
    return rows


levels_out = []
for job, lo, hi in (("ROG", 1, 50), ("NIN", 30, 100)):
    for L in range(lo, hi + 1):
        own = owned_at(job, L)
        tr = [t["traitId"] for t in traits_out if t["job"] == job and t["level"] <= L]
        levels_out.append({"job": job, "level": L, "actions": [o["actionId"] for o in own],
                           "questGated": sorted({o["questId"] for o in own if o["questId"]}), "traits": tr,
                           "gauges": [g for g, need in (("mudraCharges", 30), ("kazematoi", 54), ("ninki", 62), ("raiju", 90)) if job == "NIN" and L >= need]})
table = {"schemaVersion": 1, "lane": "kit-NIN", "builtFrom": {"head": HEAD, "generated": "data/jobs/generated/{rog,nin} (TC 2026.11.05 = 7.3)",
                                                                 "sheets": "TC Status / Quest (named_tables/exd, read-only)"},
         "classJobs": {"ROG": {"classJobId": 29, "name": "雙劍士", "levels": "1-50"},
                       "NIN": {"classJobId": 30, "name": "忍者", "levels": "30-100", "unlockQuest": {"questId": 65748, "name": quest_name(65748)}}},
         "actions": actions, "traits": traits_out, "statuses": [status_row(i) for i in STATUS_IDS],
         "gauges": [
             {"id": "mudraCharges", "name": ACT[TEN]["name"] + "/" + ACT[CHI]["name"] + "/" + ACT[JIN]["name"], "fromLevel": 30, "charges": sheet(TEN)["maxCharges"],
              "rechargeSeconds": sheet(TEN)["recastSeconds"], "cooldownGroups": [sheet(TEN)["cooldownGroup"], sheet(TEN)["additionalCooldownGroup"]],
              "rule": "one charge per ninjutsu (only the first press costs a charge: INFERRED, 3-press jutsu exceed the 2-charge cap)"},
             {"id": "kazematoi", "name": "風纏", "fromLevel": 54, "maximum": 5, "gain": "強甲破點突 combo +2 (T1 3563)", "spend": "旋風刃 -1 for +100 potency (T1 2255 [54-100]; spend 1 per hit INFERRED)"},
             {"id": "ninki", "name": "忍氣", "fromLevel": 62, "maximum": 100,
              "gain": "every 戰技 hit +5 (Trait 165); 旋風刃/強甲破點突 combo 10 at 78 (Trait 280), 15 at 84 (Trait 439); 介毒之術 +40; 命水 +50; 殘影鐮鼬 +10; 月影雷獸 +5; shadow hit +5 (not modelled)",
              "spend": "50: 7401, 7402, 16493, 36959, 36960 (cost type 27)"},
             {"id": "raiju", "name": status_row(2690)["name"], "fromLevel": 90, "maximum": 3, "gain": "雷遁之術 +1 (T1 2267 [90-100])",
              "spend": "月影雷獸爪/牙 -1 (one stack per use INFERRED); any melee 戰技 clears all (T1)"}],
         "levels": levels_out}
dump(KIT / "kit-table.json", table)

# brackets summary with opener/loop intent (web-informed)
summary = {"schemaVersion": 1, "note": "Human summary of the generated spec; the engine reads overlay/spec-rotations. Order basis: web-informed (The Balance), values local.",
           "brackets": []}
for job in ("ROG", "NIN"):
    for b in spec(job)["brackets"]:
        summary["brackets"].append({"job": job, "fromLevel": b["fromLevel"], "toLevel": b["toLevel"],
                                    "stPriority": [ABIL[e["do"]]["name"] for e in b["st"]], "aoePriority": [ABIL[e["do"]]["name"] for e in b["aoe"]],
                                    "ogcdPriority": [ABIL[e["do"]]["name"] for e in b["ogcd"]]})
dump(KIT / "rotation-brackets.json", summary)
manifest = {p.relative_to(OUT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(KIT.rglob("*.json")) if p.name != "build-manifest.json"}
dump(KIT / "build-manifest.json", {"head": HEAD, "files": manifest})
print(f"kit-NIN: {len(A)} abilities, {len(actions)} actions, {len(traits_out)} traits, {len(levels_out)} level rows; head {HEAD[:8]}")
