"""Generate the PGL/MNK, LNC/DRG, ROG/NIN and ACN/SMN/SCH catalogs, strategy files and manifest entries.

Every number (name, unlock level, icon, cast, recast, range, potency, combo potency, DoT, heal, positional, mana) is read from the
generated TC records in data/jobs/generated/<job>/actions.json at the ability's grant level; only the engine mapping (which
status a form grants, which gauge an ability fills, combo links) is written here. Statuses use the TC status names.
Run: py work/engine_jobs/make_starters.py   (writes the four catalogs, strategies/<job>.json and the manifest entries, then
calls make_curated.py for the new jobs).  Quality of everything produced here is 'outline' (docs/auto-rotation-design.md 4.3).
"""
import json, os, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
JOBS = os.path.join(ROOT, "data", "jobs")
GEN = os.path.join(JOBS, "generated")
CLIENT = "2026.11.05.0000.0000"


def load(abbr):
    d = json.load(open(os.path.join(GEN, abbr.lower(), "actions.json"), encoding="utf-8"))
    return {a["id"]: a for a in d["actions"]}, d["job"]


RECS = {}
for _a in ("pgl", "mnk", "lnc", "drg", "rog", "nin", "acn", "smn", "sch"):
    RECS[_a.upper()] = load(_a)


def rec_for(action, src):
    return RECS[src][0][action]


def bracket(rec, level):
    for b in rec["parsed"]["levelBrackets"]:
        if b["fromLevel"] <= level <= b["toLevel"]:
            return b
    raise KeyError((rec["id"], level))


def val(rec, key):
    v = bracket(rec, max(1, rec["sheet"]["unlockLevel"]))["values"][key]
    return v["value"] if isinstance(v, dict) else v


def status(sid, name, seconds, target="self", **kw):
    return dict({"id": sid, "name": name, "target": target, "seconds": seconds}, **kw)


def ability(id, action, src, jobs, cat, tags, fam=None, req=None, gp=None, **extra):
    """gp values of the form '$potency', '$comboPotency', '$dotPotency', '$healPotency', '$cast', '$recast', '$mana', '$rear', '$flank'
    are replaced by the TC value at the grant level."""
    rec = rec_for(action, src)
    sh = rec["sheet"]
    out = {"id": id, "name": rec["name"], "sourceActionIds": [action], "sourceUnlockLevel": sh["unlockLevel"],
           "iconId": sh["icon"]["id"], "minPermanentLevel": max(1, sh["unlockLevel"]), "category": cat, "jobIds": jobs}
    if fam: out["familyId"] = fam
    if req: out["requiresAll"] = req
    out["tags"] = tags
    pc = sh.get("primaryCost") or {}

    def resolve(v):
        if isinstance(v, dict): return {k: resolve(x) for k, x in v.items()}
        if isinstance(v, list): return [resolve(x) for x in v]
        if not (isinstance(v, str) and v.startswith("$")): return v
        n = v[1:]
        if n == "cast": return sh["castSeconds"]
        if n == "recast": return sh["recastSeconds"]
        if n == "mana":
            if pc.get("type") != 3: raise ValueError("no mana cost on %s" % id)
            return pc["value"] * 100
        if n in ("rear", "flank"): return val(rec, "positionalPotency." + n)
        return val(rec, n)
    resolved = {k: resolve(v) for k, v in (gp or {}).items()}
    out["gameplay"] = resolved
    out.update(extra)
    return out


# ---------------------------------------------------------------- role actions shared by the melee classes
MELEE = ["PGL", "LNC", "ROG"]


def melee_roles(src):
    return [
        ability("melee.second_wind", 7541, src, MELEE, "tactical", ["survival", "heal"], fam="melee.second_wind",
                gp={"ogcd": True, "healPotency": "$healPotency", "cooldownSeconds": "$recast", "castSeconds": "$cast"}),
        ability("melee.leg_sweep", 7863, src, MELEE, "tactical", ["control"], fam="melee.leg_sweep",
                gp={"ogcd": True, "stunSeconds": 3, "cooldownSeconds": "$recast", "rangeMeters": 3, "castSeconds": "$cast"}),
    ]


def ws(id, action, src, jobs, tags, fam, extra=None, req=None, **kw):
    """A melee weaponskill (physical, 3 m)."""
    gp = {"element": "physical", "weaponskill": True, "potency": "$potency", "rangeMeters": 3, "castSeconds": "$cast"}
    gp.update(extra or {})
    return ability(id, action, src, jobs, "active", ["physical", "melee"] + tags, fam=fam, req=req, gp=gp, **kw)


def og(id, action, src, jobs, tags, fam, extra=None, req=None, cat="active", **kw):
    gp = {"ogcd": True, "element": "physical", "potency": "$potency", "cooldownSeconds": "$recast", "castSeconds": "$cast"}
    gp.update(extra or {})
    return ability(id, action, src, jobs, cat, ["physical"] + tags, fam=fam, req=req, gp=gp, **kw)


def form(name, seconds=30):
    return status("monk_form", name, seconds)


# ---------------------------------------------------------------- PGL / MNK
def pgl_mnk():
    P, M = ["PGL"], ["MNK"]
    ab = melee_roles("PGL") + [
        ws("pgl.bootshine", 53, "PGL", P, ["form"], "monk.bootshine", {"filler": True, "applyStatus": form("盜龍身形")}),
        ws("pgl.true_strike", 54, "PGL", P, ["form"], "monk.true_strike", {"filler": True, "requiresStatus": "盜龍身形", "applyStatus": form("猛虎身形")}, req=["pgl.bootshine"]),
        ws("pgl.snap_punch", 56, "PGL", P, ["form"], "monk.snap_punch",
           {"filler": True, "requiresStatus": "猛虎身形", "positional": "flank", "positionalPotency": "$flank", "applyStatus": form("魔猿身形")}, req=["pgl.true_strike"]),
        ws("pgl.twin_snakes", 61, "PGL", P, ["form"], "monk.twin_snakes", {"filler": True, "requiresStatus": "盜龍身形", "applyStatus": form("猛虎身形")}, req=["pgl.true_strike"]),
        ws("pgl.arm_of_destroyer", 62, "PGL", P, ["form", "area"], "monk.arm_of_destroyer",
           {"areaCenteredOnCaster": True, "radiusMeters": 5, "rangeMeters": 0, "applyStatus": form("盜龍身形")}),
        ws("pgl.demolish", 66, "PGL", P, ["form"], "monk.demolish",
           {"filler": True, "requiresStatus": "猛虎身形", "positional": "rear", "positionalPotency": "$rear", "applyStatus": form("魔猿身形")}, req=["pgl.snap_punch"]),
        ws("pgl.dragon_kick", 74, "PGL", P, ["form"], "monk.dragon_kick", {"filler": True, "applyStatus": form("盜龍身形")}),
    ]
    mnk = [
        ws("mnk.rockbreaker", 70, "MNK", M, ["form", "area"], "monk.rockbreaker",
           {"areaCenteredOnCaster": True, "radiusMeters": 5, "rangeMeters": 0, "requiresStatus": "猛虎身形", "applyStatus": form("魔猿身形")}, req=["pgl.arm_of_destroyer"]),
        ws("mnk.four_point_fury", 16473, "MNK", M, ["form", "area"], "monk.four_point_fury",
           {"areaCenteredOnCaster": True, "radiusMeters": 5, "rangeMeters": 0, "requiresStatus": "盜龍身形", "applyStatus": form("猛虎身形")}, req=["pgl.arm_of_destroyer"]),
    ]
    roles = ["melee.second_wind", "melee.leg_sweep"]
    pool = [a["id"] for a in ab if a["id"].startswith("pgl.")]
    jobs = [
        {"id": "PGL", "name": "格鬥士", "partyRole": "damage", "sourceClassJobId": 2, "startingTownId": "uldah", "starterEquipmentId": "item.1680",
         "progressionTrackId": "PGL", "requiredRoleAbilityIds": roles, "allowedSkillIds": pool + roles},
        {"id": "MNK", "name": "武僧", "partyRole": "damage", "baseJobId": "PGL", "progressionTrackId": "PGL", "sourceClassJobId": 20, "promotionLevel": 30,
         "requiredUnlocks": ["jobquest.66597"], "requiredRoleAbilityIds": roles, "allowedSkillIds": pool + [a["id"] for a in mnk] + roles},
    ]
    builds = [
        {"id": "pgl.foundation", "name": "格鬥基礎", "jobIds": ["PGL"], "startingAbilityIds": ["pgl.bootshine"], "preferredTags": ["melee", "form"],
         "preferredFamilyIds": ["monk.bootshine", "monk.true_strike"], "abilityPriority": ["pgl.demolish", "pgl.snap_punch", "pgl.twin_snakes", "pgl.true_strike", "pgl.bootshine"],
         "approachDistance": 2.4, "burstPolicy": "contextual"},
        {"id": "mnk.foundation", "name": "武僧・身形連打", "jobIds": ["MNK"], "startingAbilityIds": ["pgl.bootshine", "pgl.true_strike", "pgl.snap_punch"],
         "preferredTags": ["melee", "form"], "preferredFamilyIds": ["monk.bootshine", "monk.true_strike"],
         "abilityPriority": ["pgl.demolish", "pgl.snap_punch", "pgl.twin_snakes", "pgl.true_strike", "pgl.bootshine"], "approachDistance": 2.4, "burstPolicy": "contextual"},
    ]
    return "pugilist-starter.json", "https://www.ffxiv.com.tw/web/intro/guide/battle/monk/", \
        "TC ClassJob 2 (PGL) and 20 (MNK), starter Item 1680. Everything from the TC Action sheet via data/jobs/generated/{pgl,mnk}. The three forms (魔猿/盜龍/猛虎身形) are one self status whose name is the current form; form-gated actions use requiresStatus.", jobs, ab + mnk, builds


# ---------------------------------------------------------------- LNC / DRG
def lnc_drg():
    L, D = ["LNC"], ["DRG"]
    ab = melee_roles("LNC") + [
        ws("lnc.true_thrust", 75, "LNC", L, ["combo"], "lance.true_thrust", {"filler": True}),
        ws("lnc.vorpal_thrust", 78, "LNC", L, ["combo"], "lance.vorpal_thrust", {"filler": True, "comboAfter": "lnc.true_thrust", "comboPotency": "$comboPotency"}, req=["lnc.true_thrust"]),
        ws("lnc.disembowel", 87, "LNC", L, ["combo", "buff"], "lance.disembowel",
           {"filler": True, "comboAfter": "lnc.true_thrust", "comboPotency": "$comboPotency",
            "comboApplyStatus": status("power_surge", "龍槍", 30, damageDealtMultiplier=1.1)}, req=["lnc.true_thrust"]),
        ws("lnc.full_thrust", 84, "LNC", L, ["combo"], "lance.full_thrust", {"filler": True, "comboAfter": "lnc.vorpal_thrust", "comboPotency": "$comboPotency"}, req=["lnc.vorpal_thrust"]),
        ws("lnc.chaos_thrust", 88, "LNC", L, ["combo"], "lance.chaos_thrust",
           {"filler": True, "comboAfter": "lnc.disembowel", "comboPotency": "$comboPotency",
            "comboApplyStatus": status("chaos_thrust", "櫻花怒放", 24, target="target", dotPotency="$dotPotency")}, req=["lnc.disembowel"]),
        ws("lnc.piercing_talon", 90, "LNC", L, ["ranged"], "lance.piercing_talon", {"filler": True, "preservesCombo": True, "rangeMeters": 20}),
        og("lnc.lance_charge", 85, "LNC", L, ["burst"], "lance.lance_charge",
           {"potency": None, "applyStatus": status("lance_charge", "猛槍", 20, damageDealtMultiplier=1.1)}),
    ]
    for a in ab:
        if a["id"] == "lnc.lance_charge": a["gameplay"].pop("potency"); a["gameplay"].pop("element")
    drg = [
        og("drg.jump", 92, "DRG", D, ["melee"], "lance.jump", {"rangeMeters": 20}),
        ws("drg.doom_spike", 86, "DRG", D, ["area"], "lance.doom_spike", {"areaCenteredOnCaster": True, "radiusMeters": 10, "rangeMeters": 0}),
        og("drg.dragonfire_dive", 96, "DRG", D, ["area"], "lance.dragonfire_dive",
           {"element": "fire", "radiusMeters": 5, "rangeMeters": 20, "secondaryTargetMultiplier": 0.5}),
    ]
    roles = ["melee.second_wind", "melee.leg_sweep"]
    pool = [a["id"] for a in ab if a["id"].startswith("lnc.")]
    jobs = [
        {"id": "LNC", "name": "槍術士", "partyRole": "damage", "sourceClassJobId": 4, "startingTownId": "gridania", "starterEquipmentId": "item.1819",
         "progressionTrackId": "LNC", "requiredRoleAbilityIds": roles, "allowedSkillIds": pool + roles},
        {"id": "DRG", "name": "龍騎士", "partyRole": "damage", "baseJobId": "LNC", "progressionTrackId": "LNC", "sourceClassJobId": 22, "promotionLevel": 30,
         "requiredUnlocks": ["jobquest.66603"], "requiredRoleAbilityIds": roles, "allowedSkillIds": pool + [a["id"] for a in drg] + roles},
    ]
    builds = [
        {"id": "lnc.foundation", "name": "槍術基礎", "jobIds": ["LNC"], "startingAbilityIds": ["lnc.true_thrust"], "preferredTags": ["melee", "combo"],
         "preferredFamilyIds": ["lance.true_thrust", "lance.vorpal_thrust"], "abilityPriority": ["lnc.full_thrust", "lnc.vorpal_thrust", "lnc.true_thrust"],
         "approachDistance": 2.4, "burstPolicy": "contextual"},
        {"id": "drg.foundation", "name": "龍騎士・龍槍連刺", "jobIds": ["DRG"], "startingAbilityIds": ["lnc.true_thrust", "lnc.vorpal_thrust"],
         "preferredTags": ["melee", "combo"], "preferredFamilyIds": ["lance.true_thrust", "lance.chaos_thrust"],
         "abilityPriority": ["lnc.chaos_thrust", "lnc.full_thrust", "lnc.disembowel", "lnc.vorpal_thrust", "lnc.true_thrust"], "approachDistance": 2.4, "burstPolicy": "contextual"},
    ]
    return "lancer-starter.json", "https://www.ffxiv.com.tw/web/intro/guide/battle/dragoon/", \
        "TC ClassJob 4 (LNC) and 22 (DRG), starter Item 1819. Everything from the TC Action sheet via data/jobs/generated/{lnc,drg}. Movement actions (龍翼滑翔, 迴避跳躍) are not modelled.", jobs, ab + drg, builds


# ---------------------------------------------------------------- ROG / NIN
def rog_nin():
    R, N = ["ROG"], ["NIN"]
    ab = melee_roles("ROG") + [
        ws("rog.spinning_edge", 2240, "ROG", R, ["combo"], "dagger.spinning_edge", {"filler": True}),
        ws("rog.gust_slash", 2242, "ROG", R, ["combo"], "dagger.gust_slash", {"filler": True, "comboAfter": "rog.spinning_edge", "comboPotency": "$comboPotency"}, req=["rog.spinning_edge"]),
        ws("rog.aeolian_edge", 2255, "ROG", R, ["combo"], "dagger.aeolian_edge", {"filler": True, "comboAfter": "rog.gust_slash", "comboPotency": "$comboPotency"}, req=["rog.gust_slash"]),
        ws("rog.death_blossom", 2254, "ROG", R, ["area"], "dagger.death_blossom", {"areaCenteredOnCaster": True, "radiusMeters": 5, "rangeMeters": 0}),
        ws("rog.throwing_dagger", 2247, "ROG", R, ["ranged"], "dagger.throwing_dagger", {"filler": True, "preservesCombo": True, "rangeMeters": 20}),
        og("rog.mug", 2248, "ROG", R, ["debuff"], "dagger.mug",
           {"applyStatus": status("mug", "受傷加重", 20, target="target", damageTakenMultiplier=1.05)}),
    ]
    nin = [og("nin.assassinate", 2246, "NIN", N, ["melee"], "dagger.assassinate")]
    roles = ["melee.second_wind", "melee.leg_sweep"]
    pool = [a["id"] for a in ab if a["id"].startswith("rog.")]
    # ClassJob 29 (ROG) has no starting town and no starter weapon in the TC sheet (both 0): neither class nor NIN can be created or
    # recruited by the starter-class planner until a source for them is verified (docs/auto-rotation-design.md 4.2 data gaps).
    jobs = [
        {"id": "ROG", "name": "雙劍士", "partyRole": "damage", "sourceClassJobId": 29, "progressionTrackId": "ROG", "requiredRoleAbilityIds": roles, "allowedSkillIds": pool + roles},
        {"id": "NIN", "name": "忍者", "partyRole": "damage", "baseJobId": "ROG", "progressionTrackId": "ROG", "sourceClassJobId": 30, "promotionLevel": 30,
         "requiredUnlocks": ["jobquest.65748"], "requiredRoleAbilityIds": roles, "allowedSkillIds": pool + [a["id"] for a in nin] + roles},
    ]
    builds = [
        {"id": "rog.foundation", "name": "雙劍基礎", "jobIds": ["ROG"], "startingAbilityIds": ["rog.spinning_edge"], "preferredTags": ["melee", "combo"],
         "preferredFamilyIds": ["dagger.spinning_edge", "dagger.gust_slash"], "abilityPriority": ["rog.aeolian_edge", "rog.gust_slash", "rog.spinning_edge"],
         "approachDistance": 2.4, "burstPolicy": "contextual"},
        {"id": "nin.foundation", "name": "忍者・影刃連擊", "jobIds": ["NIN"], "startingAbilityIds": ["rog.spinning_edge", "rog.gust_slash"],
         "preferredTags": ["melee", "combo"], "preferredFamilyIds": ["dagger.spinning_edge", "dagger.aeolian_edge"],
         "abilityPriority": ["rog.aeolian_edge", "rog.gust_slash", "rog.spinning_edge"], "approachDistance": 2.4, "burstPolicy": "contextual"},
    ]
    return "rogue-starter.json", "https://www.ffxiv.com.tw/web/intro/guide/battle/ninja/", \
        "TC ClassJob 29 (ROG) and 30 (NIN). Everything from the TC Action sheet via data/jobs/generated/{rog,nin}. Mudra and Ninjutsu are not modelled.", jobs, ab + nin, builds


# ---------------------------------------------------------------- ACN / SMN / SCH
CASTER = ["ACN"]


def spell(id, action, src, jobs, tags, fam, extra=None, req=None, cat="active", **kw):
    gp = {"element": "unaspected", "potency": "$potency", "castSeconds": "$cast", "manaCost": "$mana", "rangeMeters": 25}
    gp.update(extra or {})
    return ability(id, action, src, jobs, cat, ["magic"] + tags, fam=fam, req=req, gp=gp, **kw)


def acn_smn_sch():
    A, S, H = ["ACN"], ["SMN"], ["SCH"]
    af = lambda n: {"aetherflow": n}
    acn = [
        spell("acn.ruin", 163, "ACN", A, ["single"], "arcane.ruin", {"filler": True}),
        spell("acn.ruin_ii", 172, "ACN", A, ["single"], "arcane.ruin", {"filler": True}, req=["acn.ruin"], cat="evolution", rank=2, replaces=["acn.ruin"]),
        spell("acn.outburst", 16511, "ACN", A, ["area"], "arcane.outburst", {"radiusMeters": 5}),
        og("acn.energy_drain", 16508, "ACN", A, ["gauge"], "arcane.energy_drain", {"element": "unaspected", "rangeMeters": 25, "gaugeGain": af(2)}),
        og("acn.fester", 181, "ACN", A, ["gauge"], "arcane.fester", {"element": "unaspected", "rangeMeters": 25, "cooldownSeconds": "$recast", "gaugeCost": af(1)}),
        ability("acn.resurrection", 173, "ACN", A, "tactical", ["heal", "raise"], fam="arcane.raise",
                gp={"raise": True, "rangeMeters": 30, "castSeconds": "$cast", "manaCost": "$mana"}),
    ]
    smn = [og("smn.painflare", 3578, "SMN", S, ["gauge", "area"], "arcane.painflare",
              {"element": "unaspected", "radiusMeters": 5, "rangeMeters": 25, "gaugeCost": af(1)})]
    sch = [
        spell("sch.ruin", 17869, "SCH", H, ["single"], "scholar.ruin", {"filler": True}),
        spell("sch.bio", 17864, "SCH", H, ["dot"], "scholar.bio", {"potency": 1,
              "applyStatus": status("bio", "毒化", 30, target="target", dotPotency="$dotPotency")}),
        spell("sch.bio_ii", 17865, "SCH", H, ["dot"], "scholar.bio", {"potency": 1,
              "applyStatus": status("bio", "毒化", 30, target="target", dotPotency="$dotPotency")}, req=["sch.bio"], cat="evolution", rank=2, replaces=["sch.bio"]),
        spell("sch.art_of_war", 16539, "SCH", H, ["area"], "scholar.art_of_war", {"areaCenteredOnCaster": True, "radiusMeters": 5, "rangeMeters": 0}),
        ability("sch.physick", 190, "SCH", H, "tactical", ["heal", "single"], fam="scholar.physick",
                gp={"healPotency": "$healPotency", "rangeMeters": 30, "castSeconds": "$cast", "manaCost": "$mana"}),
        ability("sch.adloquium", 185, "SCH", H, "tactical", ["heal", "single", "shield"], fam="scholar.adloquium",
                gp={"healPotency": "$healPotency", "rangeMeters": 30, "castSeconds": "$cast", "manaCost": "$mana",
                    "applyStatus": status("galvanize", "鼓舞", 30, target="ally", shieldPotency=375)}),
        ability("sch.succor", 186, "SCH", H, "tactical", ["heal", "area", "shield"], fam="scholar.succor",
                gp={"healPotency": "$healPotency", "healArea": True, "areaCenteredOnCaster": True, "radiusMeters": 20, "rangeMeters": 20,
                    "castSeconds": "$cast", "manaCost": "$mana", "applyStatus": status("succor", "士氣高揚之策", 30, target="party", radiusMeters=20, shieldPotency=230)}),
        ability("sch.lustrate", 189, "SCH", H, "tactical", ["heal", "single", "gauge"], fam="scholar.lustrate",
                gp={"ogcd": True, "healPotency": "$healPotency", "rangeMeters": 30, "castSeconds": "$cast", "cooldownSeconds": "$recast", "gaugeCost": af(1)}),
        ability("sch.aetherflow", 166, "SCH", H, "tactical", ["gauge", "mana"], fam="scholar.aetherflow",
                gp={"ogcd": True, "castSeconds": "$cast", "cooldownSeconds": "$recast", "gaugeGain": af(3), "restoreManaFraction": 0.2}),
        ability("sch.esuna", 7568, "SCH", H, "tactical", ["heal", "cleanse"], fam="healer.esuna",
                gp={"cleanseOrWard": True, "durationSeconds": 0, "rangeMeters": 30, "castSeconds": "$cast", "manaCost": "$mana"}),
        ability("sch.swiftcast", 7561, "SCH", H, "tactical", ["mobile", "instant-cast"], fam="healer.swiftcast",
                gp={"ogcd": True, "roleEffect": "swiftcast", "manualIntervention": True, "cooldownSeconds": "$recast", "durationSeconds": 10, "castSeconds": "$cast"}),
        ability("sch.lucid_dreaming", 7562, "SCH", H, "tactical", ["mana", "recovery"], fam="healer.lucid_dreaming",
                gp={"ogcd": True, "roleEffect": "lucid", "manualIntervention": True, "cooldownSeconds": "$recast", "durationSeconds": 21, "castSeconds": "$cast"}),
    ]
    acn_pool = ["acn.ruin", "acn.ruin_ii", "acn.outburst", "acn.energy_drain", "acn.fester"]
    sch_ids = [a["id"] for a in sch]
    jobs = [
        {"id": "ACN", "name": "巴術士", "partyRole": "damage", "sourceClassJobId": 26, "startingTownId": "limsa", "starterEquipmentId": "item.2142",
         "progressionTrackId": "ACN", "manaPerThreeSeconds": 200, "requiredRoleAbilityIds": ["acn.resurrection"], "allowedSkillIds": acn_pool + ["acn.resurrection"]},
        {"id": "SMN", "name": "召喚士", "partyRole": "damage", "baseJobId": "ACN", "progressionTrackId": "ACN", "sourceClassJobId": 27, "promotionLevel": 30,
         "manaPerThreeSeconds": 200, "requiredUnlocks": ["jobquest.66627"], "requiredRoleAbilityIds": ["acn.resurrection"],
         "allowedSkillIds": acn_pool + ["smn.painflare", "acn.resurrection"]},
        {"id": "SCH", "name": "學者", "partyRole": "healer", "baseJobId": "ACN", "progressionTrackId": "ACN", "sourceClassJobId": 28, "promotionLevel": 30,
         "manaPerThreeSeconds": 200, "requiredUnlocks": ["jobquest.66633"],
         "requiredRoleAbilityIds": ["acn.resurrection", "sch.physick", "sch.succor", "sch.esuna", "sch.swiftcast", "sch.lucid_dreaming", "sch.lustrate", "sch.aetherflow"],
         "allowedSkillIds": [i for i in sch_ids if i in ("sch.ruin", "sch.bio", "sch.bio_ii", "sch.art_of_war")] + ["acn.resurrection"] +
                            [i for i in sch_ids if i not in ("sch.ruin", "sch.bio", "sch.bio_ii", "sch.art_of_war")]},
    ]
    builds = [
        {"id": "acn.foundation", "name": "巴術基礎", "jobIds": ["ACN"], "startingAbilityIds": ["acn.ruin"], "preferredTags": ["magic", "single"],
         "preferredFamilyIds": ["arcane.ruin"], "abilityPriority": ["acn.fester", "acn.ruin_ii", "acn.ruin"], "approachDistance": 20, "burstPolicy": "contextual"},
        {"id": "smn.foundation", "name": "召喚士・乙太流", "jobIds": ["SMN"], "startingAbilityIds": ["acn.ruin"], "preferredTags": ["magic", "gauge"],
         "preferredFamilyIds": ["arcane.ruin", "arcane.painflare"], "abilityPriority": ["smn.painflare", "acn.fester", "acn.ruin_ii", "acn.ruin"], "approachDistance": 20, "burstPolicy": "contextual"},
        {"id": "sch.foundation", "name": "學者・鼓舞之策", "jobIds": ["SCH"], "startingAbilityIds": ["sch.ruin", "sch.physick"], "preferredTags": ["heal", "shield"],
         "preferredFamilyIds": ["scholar.physick", "scholar.adloquium"], "abilityPriority": ["sch.adloquium", "sch.physick", "sch.bio", "sch.ruin"],
         "burstPolicy": "contextual", "healBelowHealthFraction": 0.65},
    ]
    return "arcanist-starter.json", "https://www.ffxiv.com.tw/web/intro/guide/battle/summoner/", \
        "TC ClassJob 26 (ACN), 27 (SMN), 28 (SCH), starter Item 2142. Everything from the TC Action sheet via data/jobs/generated/{acn,smn,sch}. Carbuncle, the summoned Egis and the fairy are pets and are not modelled.", jobs, acn + smn + sch, builds


FILES = [pgl_mnk, lnc_drg, rog_nin, acn_smn_sch]

# The abilities' remaining '$' placeholders are resolved in `ability`; the values below that are plain numbers are TC tooltip
# facts recorded in the TC text (ability name / action id in the comment of each status above).


def strategy(job, first=1):
    sel = lambda *n: [{"selector": x} for x in n]
    return {"schemaVersion": 1, "job": job, "note": "Generic selector order for a new job; the live loop is the autoRotation block of curated/%s.kit.json." % job.lower(),
            "brackets": [{"fromLevel": first, "toLevel": 100, "status": "pending-reference",
                          "source": "TC tooltips of the Lv1-50 kit; recorded rotation differs (docs/jobs.md)",
                          "steps": sel("heal-forecast", "cleanse", "acquire-target", "song", "charged-arrow", "haste-on-boss", "mitigation-on-telegraph",
                                       "barrier-when-low", "combo-heal", "area-sweep", "priority")}]}


def main():
    new_jobs, written, promo = [], [], {}
    for build in FILES:
        fname, ref, scope, jobs, abilities, builds = build()
        for a in abilities:
            g = a["gameplay"]
            for k in [k for k, v in g.items() if v is None]: del g[k]
        # one definition per shared role ability id
        seen, unique = set(), []
        for a in abilities:
            if a["id"] in seen: continue
            seen.add(a["id"]); unique.append(a)
        data = {"schemaVersion": 1, "sourceClientVersion": CLIENT, "reference": ref, "scope": scope, "jobs": jobs, "abilities": unique, "builds": builds}
        json.dump(data, open(os.path.join(JOBS, fname), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        written.append(fname)
        new_jobs += [j["id"] for j in jobs]
        promo.update({j["id"]: j.get("promotionLevel", 1) for j in jobs})
    # melee role abilities appear in three files; keep the first definition only
    seen = set()
    for fname in written:
        p = os.path.join(JOBS, fname)
        d = json.load(open(p, encoding="utf-8"))
        d["abilities"] = [a for a in d["abilities"] if not (a["id"] in seen or seen.add(a["id"]))]
        json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for j in new_jobs:
        json.dump(strategy(j, promo[j]), open(os.path.join(JOBS, "strategies", j.lower() + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    mp = os.path.join(JOBS, "catalog-manifest.json")
    man = json.load(open(mp, encoding="utf-8"))
    for f in written:
        if f not in man["files"]: man["files"].append(f)
    json.dump(man, open(mp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("wrote", written, new_jobs)
    if "--no-curated" not in sys.argv:
        subprocess.check_call([sys.executable, os.path.join(ROOT, "work", "engine_jobs", "make_curated.py")] + new_jobs)


if __name__ == "__main__" and "--rotation" not in sys.argv:
    main()


# ---------------------------------------------------------------- autoRotation blocks (outline quality)
def write_auto_rotation(jobs):
    cur = os.path.join(JOBS, "curated")
    arc = json.load(open(os.path.join(cur, "arc.kit.json"), encoding="utf-8"))["autoRotation"]
    cnj = json.load(open(os.path.join(cur, "cnj.kit.json"), encoding="utf-8"))["autoRotation"]
    models = json.load(open(os.path.join(cur, "auto-rotation-models.json"), encoding="utf-8"))
    for j in jobs:
        kp = os.path.join(cur, j.lower() + ".kit.json")
        kit = json.load(open(kp, encoding="utf-8"))
        if j == "SCH":
            block = json.loads(json.dumps(cnj))
            block["quality"] = "outline: healer-v1 driven by the pet-less SCH kit, not reviewed against a guide; marked as outline in docs/auto-rotation-design.md 4.3"
            block["note"] = ("Actions are chosen by gameplay keys from the owned, level-legal kit. Fairy, Whispering Dawn, Fey Illumination, Sacred Soil, Recitation, "
                             "Embrace and Energy Drain are not modelled (pets, ground zones, healer off-GCD damage).")
        else:
            block = json.loads(json.dumps(arc))
            block["quality"] = ("outline: generic combo/form/proc/AoE loop built from the TC kit, not reviewed against a guide; marked as outline in "
                                "docs/auto-rotation-design.md 4.3. Missing mechanics are listed in the 4.2 data-gap list.")
            block["design"] = "docs/auto-rotation-design.md 3.9.4 (outline); engine: src/Reimagined.Combat/RoleRotation.cs PlanDamageLoop"
            block["thresholds"]["dotRefreshSeconds"]["source"] = "implementation_choice (3 s window, as the ARC outline block)"
            block["thresholds"]["selfHealBelowFraction"]["source"] = "implementation_choice (as the ARC outline block)"
            block["areaBreakpoints"] = [{"fromLevel": 1, "targets": 3, "source": "implementation_choice (3 targets, as the ARC outline block)"}]
        kit["autoRotation"] = block
        json.dump(kit, open(kp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        models["models"][j] = block["model"]
    json.dump(models, open(os.path.join(cur, "auto-rotation-models.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__" and "--rotation" in sys.argv:
    write_auto_rotation(["PGL", "MNK", "LNC", "DRG", "ROG", "NIN", "ACN", "SMN", "SCH"])
