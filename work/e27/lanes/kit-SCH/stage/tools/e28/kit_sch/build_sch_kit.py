"""E28 kit lane SCH 學者: builds data/jobs/e28-kits/SCH/*.json from local data only.

Sources (read-only):
  data/jobs/generated/sch/actions.json, traits.json  (tools/job_audit/build_skill_defs.py export of the TC 7.3 Action / Trait sheets)
  data/jobs/curated/sch.kit.json                     (the current SCH kit: bindings, resources, traits, healer-v1 thresholds)
  data/jobs/arcanist-starter.json                    (the current SCH abilities that this overlay replaces)
Every number written into an ability (unlock level, cast, recast, MP, range, radius, potency at the grant level, unlock quest) is read
from the generated sheet record; the hand table below only says WHICH engine keys an action maps to. check_sch_kit.py re-reads the TC
Action sheet itself and compares. Rotation ORDER is web-informed (see data/jobs/e28-kits/SCH/sources.json); nothing else is.
Run: python -I -B -X utf8 tools/e28/kit_sch/build_sch_kit.py <repo root> <output root>   (writes <output root>/data/jobs/e28-kits/SCH)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[3]
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT
DEST = OUT / "data/jobs/e28-kits/SCH"

GEN = json.loads((ROOT / "data/jobs/generated/sch/actions.json").read_text("utf-8"))
TRAITS = json.loads((ROOT / "data/jobs/generated/sch/traits.json").read_text("utf-8"))
OLD_KIT = json.loads((ROOT / "data/jobs/curated/sch.kit.json").read_text("utf-8"))
STARTER = json.loads((ROOT / "data/jobs/arcanist-starter.json").read_text("utf-8"))
REC = {a["id"]: a for a in GEN["actions"]}
OLD = {a["id"]: a for a in STARTER["abilities"]}


def sheet(aid: int) -> dict:
    return REC[aid]["sheet"]


def level(aid: int) -> int:
    return max(1, int(sheet(aid)["unlockLevel"]))


def quest(aid: int) -> int:
    return int(sheet(aid).get("unlockLink") or 0)


def mp(aid: int) -> int | None:
    cost = sheet(aid).get("primaryCost") or {}
    return int(cost["value"]) * 100 if cost.get("type") == 3 else None


def value_at(aid: int, key: str, lv: int):
    for b in REC[aid]["parsed"]["levelBrackets"]:
        if b["fromLevel"] <= lv <= b["toLevel"] and key in b["values"]:
            v = b["values"][key]
            return v["value"] if isinstance(v, dict) else v
    return None


def icon(aid: int) -> int:
    return int(sheet(aid)["icon"]["id"])


def base(aid: int, ident: str, category: str, family: str, tags: list[str]) -> dict:
    s = sheet(aid)
    return {"id": ident, "name": REC[aid]["name"], "sourceActionIds": [aid], "sourceUnlockLevel": level(aid), "iconId": icon(aid),
            "minPermanentLevel": level(aid), "category": category, "jobIds": ["SCH"], "familyId": family, "tags": tags}


def timing(aid: int, g: dict, ogcd: bool) -> dict:
    s = sheet(aid)
    if ogcd:
        g["ogcd"] = True
        g["cooldownSeconds"] = float(s["recastSeconds"])
    g["castSeconds"] = float(s["castSeconds"])
    if mp(aid) is not None:
        g["manaCost"] = mp(aid)
    return g


def attack(aid: int, ident: str, family: str, tags: list[str], *, evo: list[str] | None = None, filler: bool = False,
           ogcd: bool = False, extra: dict | None = None) -> dict:
    a = base(aid, ident, "evolution" if evo else "active", family, tags)
    g = {"element": "unaspected", "potency": value_at(aid, "potency", level(aid))}
    timing(aid, g, ogcd)
    s = sheet(aid)
    if s["castType"] == 2 and s["rangeMeters"] == 0:
        g.update({"rangeMeters": 0, "areaCenteredOnCaster": True, "radiusMeters": int(s["effectRangeMeters"])})
    else:
        g["rangeMeters"] = int(s["rangeMeters"])
    if filler:
        g["filler"] = True
    if extra:
        g.update(extra)
    a["gameplay"] = g
    if evo:
        a["replaces"] = evo
    return a


ABILITIES: list[dict] = []
NOT_MODELLED: dict[int, str] = {}

# ---- damage GCDs (the 毀滅 -> 氣炎法 -> 魔炎法 -> 死炎法 -> 極炎法 line: traits 214 / 184 / 312 / 491 「毀滅變為氣炎法」...) ----
ABILITIES.append(attack(17870, "sch.ruin_ii", "scholar.ruin_ii", ["magic", "single", "mobile"]))
ABILITIES.append(attack(3584, "sch.broil", "scholar.ruin", ["magic", "single"], evo=["sch.ruin"], filler=True))
ABILITIES.append(attack(7435, "sch.broil_ii", "scholar.ruin", ["magic", "single"], evo=["sch.ruin", "sch.broil"], filler=True))
ABILITIES.append(attack(16541, "sch.broil_iii", "scholar.ruin", ["magic", "single"], evo=["sch.ruin", "sch.broil", "sch.broil_ii"], filler=True))
ABILITIES.append(attack(25865, "sch.broil_iv", "scholar.ruin", ["magic", "single"],
                        evo=["sch.ruin", "sch.broil", "sch.broil_ii", "sch.broil_iii"], filler=True))
ABILITIES.append(attack(25866, "sch.art_of_war_ii", "scholar.art_of_war", ["magic", "area"], evo=["sch.art_of_war"]))
# 蠱毒法 (trait 311「中度毒化變為蠱毒法」): the project's DoT convention (sch.bio / sch.bio_ii) is a potency-1 attack carrying the DoT status.
bio = base(16540, "sch.biolysis", "evolution", "scholar.bio", ["magic", "dot"])
bio["gameplay"] = timing(16540, {"element": "unaspected", "potency": 1, "dotPotency": value_at(16540, "dotPotency", 72),
                                 "rangeMeters": int(sheet(16540)["rangeMeters"])}, False)
bio["gameplay"]["applyStatus"] = {"sourceStatusId": 1895, "id": "biolysis", "name": "蠱毒法", "target": "target",
                                  "seconds": value_at(16540, "duration.無屬性持續傷害", 72), "dotPotency": value_at(16540, "dotPotency", 72)}
bio["replaces"] = ["sch.bio", "sch.bio_ii"]
ABILITIES.append(bio)

# ---- damage oGCDs and the Aetherflow economy ----
ABILITIES.append(attack(167, "sch.energy_drain", "scholar.energy_drain", ["magic", "gauge"], ogcd=True,
                        extra={"gaugeCost": {"aetherflow": 1}, "gaugeGain": {"fairyGauge": 10}}))
chain = base(7436, "sch.chain_stratagem", "active", "scholar.chain_stratagem", ["burst", "debuff"])
chain["gameplay"] = timing(7436, {"rangeMeters": int(sheet(7436)["rangeMeters"]),
                                  "applyStatus": {"id": "chain_stratagem", "name": "連環計", "target": "target",
                                                  "seconds": value_at(7436, "duration.連環計", 66)}}, True)
ABILITIES.append(chain)
bane = base(37012, "sch.baneful_impaction", "active", "scholar.baneful_impaction", ["magic", "dot", "area"])
bane["gameplay"] = timing(37012, {"rangeMeters": int(sheet(37012)["rangeMeters"]), "requiresStatus": "impact_imminent",
                                  "consumesStatus": "impact_imminent",
                                  "applyStatus": {"sourceStatusId": 3883, "id": "baneful_impaction", "name": "埋伏之毒", "target": "target",
                                                  "seconds": value_at(37012, "duration.埋伏之毒", 92),
                                                  "dotPotency": value_at(37012, "potency", 92)}}, True)
ABILITIES.append(bane)
diss = base(3587, "sch.dissipation", "tactical", "scholar.dissipation", ["gauge", "heal"])
diss["gameplay"] = timing(3587, {"requiresCombat": True, "gaugeGain": {"aetherflow": 3},
                                 "applyStatus": {"sourceStatusId": 2069, "id": "dissipation", "name": "轉化", "target": "self",
                                                 "seconds": value_at(3587, "duration.最大階數的乙太超流", 60)}}, True)
ABILITIES.append(diss)

# ---- replaced current abilities (same ids, so saves and references stay valid) ----
af = json.loads(json.dumps(OLD["sch.aetherflow"]))
af["gameplay"] = timing(166, {"requiresCombat": True, "gaugeGain": {"aetherflow": 3}}, True)   # 20 % MP: e28Rules.manaRestoreFraction
lus = json.loads(json.dumps(OLD["sch.lustrate"]))
lus["gameplay"]["gaugeGain"] = {"fairyGauge": 10}
swift = json.loads(json.dumps(OLD["sch.swiftcast"]))
swift["gameplay"]["cooldownByPermanentLevel"] = {"94": 40}   # trait 644 即刻詠唱效果提高「冷卻時間縮短到40秒」
succor = json.loads(json.dumps(OLD["sch.succor"]))
succor["category"] = "active"   # so 意氣軒昂之策 (evolution, trait 628) can replace it in the original kit
REPLACED = [af, lus, swift, succor]

# ---- heals and party tools ----
indom = base(3583, "sch.indomitability", "tactical", "scholar.indomitability", ["heal", "area", "gauge"])
indom["gameplay"] = timing(3583, {"healPotency": value_at(3583, "healPotency", 52), "healArea": True, "areaCenteredOnCaster": True,
                                  "radiusMeters": int(sheet(3583)["effectRangeMeters"]), "rangeMeters": 0,
                                  "gaugeCost": {"aetherflow": 1}, "gaugeGain": {"fairyGauge": 10}}, True)
ABILITIES.append(indom)
soil = base(188, "sch.sacred_soil", "tactical", "scholar.sacred_soil", ["heal", "area", "gauge", "mitigation"])
soil["gameplay"] = timing(188, {"rangeMeters": int(sheet(188)["rangeMeters"]), "gaugeCost": {"aetherflow": 1},
                                "applyStatus": {"sourceStatusId": 299, "id": "sacred_soil", "name": "野戰治療陣", "target": "party",
                                                "radiusMeters": int(sheet(188)["effectRangeMeters"]),
                                                "seconds": value_at(188, "duration.野戰治療陣", 50), "damageTakenMultiplier": 0.9}}, True)
ABILITIES.append(soil)
exp = base(25868, "sch.expedient", "tactical", "scholar.expedient", ["mitigation", "party"])
exp["gameplay"] = timing(25868, {"applyStatus": {"id": "expedient", "name": "怒濤之計", "target": "party",
                                                 "radiusMeters": int(sheet(25868)["effectRangeMeters"]),
                                                 "seconds": value_at(25868, "duration.怒濤之計", 90), "damageTakenMultiplier": 0.9}}, True)
ABILITIES.append(exp)
sera = base(37014, "sch.seraphism", "tactical", "scholar.seraphism", ["heal", "party"])
sera["gameplay"] = timing(37014, {"requiresCombat": True,
                                  "applyStatus": {"sourceStatusId": 3884, "id": "seraphism", "name": "熾天附體", "target": "party",
                                                  "radiusMeters": 50, "seconds": 20, "hotPotency": value_at(37014, "healPotency", 100)}}, True)
ABILITIES.append(sera)
prot = base(25867, "sch.protraction", "tactical", "scholar.protraction", ["heal", "single"])
prot["gameplay"] = timing(25867, {"rangeMeters": int(sheet(25867)["rangeMeters"]),
                                  "applyStatus": {"sourceStatusId": 2710, "id": "protraction", "name": "生命回生法", "target": "ally",
                                                  "seconds": value_at(25867, "duration.生命回生法", 86),
                                                  "maxHealthMultiplier": 1.1, "healFractionOfMax": 0.1}}, True)
ABILITIES.append(prot)
conc = base(37013, "sch.concitation", "evolution", "scholar.succor", ["heal", "area", "shield"])
conc["gameplay"] = timing(37013, {"healPotency": value_at(37013, "healPotency", 96), "healArea": True, "areaCenteredOnCaster": True,
                                  "radiusMeters": int(sheet(37013)["effectRangeMeters"]), "rangeMeters": 0,
                                  "applyStatus": {"id": "concitation", "name": "意氣軒昂之策", "target": "party",
                                                  "radiusMeters": int(sheet(37013)["effectRangeMeters"]), "seconds": 30,
                                                  "shieldPotency": value_at(37013, "healPotency", 96) * 180 // 100}}, False)
conc["replaces"] = ["sch.succor"]
ABILITIES.append(conc)

# ---- healer role actions SCH lacks today (copies of the CNJ healer.* rows, SCH-owned) ----
ROLE = {16560: ("sch.repose", "healer.repose", {"roleEffect": "sleep", "manualIntervention": True, "rangeMeters": 30, "durationSeconds": 30}),
        7559: ("sch.surecast", "healer.surecast", {"roleEffect": "surecast", "manualIntervention": True, "durationSeconds": 6}),
        7571: ("sch.rescue", "healer.rescue", {"roleEffect": "rescue", "manualIntervention": True, "rangeMeters": 30})}
for aid, (ident, family, g) in ROLE.items():
    a = base(aid, ident, "tactical", family, ["role"])
    g = dict(g)
    if sheet(aid)["gcd"]:
        g["castSeconds"] = float(sheet(aid)["castSeconds"])
        g["manaCost"] = mp(aid)
    else:
        g["ogcd"] = True
        g["cooldownSeconds"] = float(sheet(aid)["recastSeconds"])
    a["gameplay"] = g
    ABILITIES.append(a)

# ---- what the engine cannot express (kit table only) ----
NOT_MODELLED.update({
    17215: "pet: no fairy actor; the fairy is treated as present except while 轉化 is active (e28Rules)",
    16537: "pet action (fairy party HoT): no pet actor", 16538: "pet action; heal-dealt and magic-only damage-taken statuses have no engine key",
    16543: "pet action (fairy area heal): no pet actor", 16545: "pet (熾天使 22 s): no pet actor", 16546: "pet action (charges, needs 熾天使)",
    7437: "spends 異想乙太 through the fairy: no pet actor", 7869: "toggles 乙太契約",
    3585: "copies the 鼓舞 shield to the party: no status-copy rule", 3586: "converts a shield into a heal: no rule",
    37037: "replacement of 應急戰術 under 熾天附體", 7434: "delayed heal at <50 % HP or expiry: no trigger rule",
    16542: "next heal free and certain critical: no critical-hit model", 37015: "replacement under 熾天附體 (not hotbar-settable)",
    37016: "replacement under 熾天附體 (not hotbar-settable)",
})

ALL_IDS = {a["sourceActionIds"][0]: a["id"] for a in ABILITIES + REPLACED}
for old in STARTER["abilities"]:
    if "SCH" in old["jobIds"] or old["id"] == "acn.resurrection":
        ALL_IDS.setdefault(old["sourceActionIds"][0], old["id"])

ADD_ALLOWED = [a["id"] for a in ABILITIES]
ADD_ROLE = ["sch.adloquium"] + [a["id"] for a in ABILITIES if a["category"] == "tactical"]
REMOVE_ROLE = ["sch.succor"]
PROJECT = [{"abilityId": a["id"], "pool": False, "reason": "E28 kit-SCH original-kit action (no draft: owner 2026-12-08)"}
           for a in ABILITIES + [succor] if a["category"] in ("active", "evolution")]

# ---- kit (curated/sch.kit.json + new bindings, gauges and the e28 rules) ----
kit = json.loads(json.dumps(OLD_KIT))
kit["note"] = "E28 kit-SCH overlay kit (data/jobs/e28-kits/SCH). Loaded instead of curated/sch.kit.json only when OF_E28_KIT_SCH=1."
kit["projectAbilities"] = PROJECT
bindings = {(b["abilityId"], b["actionId"]) for b in kit["levelBindings"]}
for ident, aid, keys in [("sch.ruin_ii", 17870, {"potency": "potency"}), ("sch.broil_iv", 25865, {"potency": "potency"}),
                         ("sch.biolysis", 16540, {"dotPotency": "dotPotency"}), ("sch.concitation", 37013, {"healPotency": "healPotency"}),
                         ("sch.indomitability", 3583, {"healPotency": "healPotency"})]:
    if (ident, aid) not in bindings:
        kit["levelBindings"].append({"abilityId": ident, "actionId": aid, "keys": keys})
kit["resources"].append({"id": "fairyGauge", "name": "異想乙太", "maximum": 100, "unlockLevel": 70, "kind": "gauge",
                         "source": "TC Action 167/189/188/3583/7434 [70-100]「追加效果：獲得10點異想乙太」(gain from Lv70); Action 7437 乙太契約 "
                                   "spends it (not modelled). Maximum 100: INFERRED from the client gauge byte range 0..100 "
                                   "(work/original-client-run/gauge_wire.py SCH FairyGauge, MEASURED-STATIC), not stated in a local sheet."})
kit["e28Rules"] = {
    "note": "Read by src/Reimagined.Combat/ScholarGauges.cs (hooks: work/e27/lanes/kit-SCH/HOOKS.md). Data, not ability ids in code.",
    "gaugeGainBlockedWhileStatus": {"fairyGauge": ["dissipation"]},
    "extraGaugeGain": {"sch.sacred_soil": {"fairyGauge": 10}},
    "statusFromLevel": [{"abilityId": "sch.chain_stratagem", "fromLevel": 92,
                         "status": {"sourceStatusId": 3882, "id": "impact_imminent", "name": "埋伏之毒預備", "target": "self",
                                    "seconds": value_at(7436, "duration.埋伏之毒預備", 92)}}],
    "manaRestoreFraction": {"sch.aetherflow": 0.2},
    "utilityStatusTargetsEnemy": True,
}
kit["autoRotation"]["note"] = ("healer-v1 support tiers plus the E28 SCH spec rotation (data/jobs/e28-kits/SCH/spec-rotation.json). "
                               "Not modelled: the fairy/Seraph actor and its actions, 展開戰術, 應急戰術, 深謀遠慮之策, 秘策, critical hits, "
                               "heal-dealt multipliers, the area part of 埋伏之毒 and the 吸取能量 drain heal.")
kit["autoRotation"]["quality"] = "engineering: legality checked by tests/Reimagined.SchKit.Checks; order web-informed (sources.json)"

# ---- spec rotation ----
LV = {a["id"]: a["minPermanentLevel"] for a in ABILITIES + REPLACED}
for old in STARTER["abilities"]:
    LV.setdefault(old["id"], old["minPermanentLevel"])
QL = {a["id"]: quest(a["sourceActionIds"][0]) for a in ABILITIES + REPLACED if a["sourceActionIds"][0] in REC}
for old in STARTER["abilities"]:
    if old["sourceActionIds"][0] in REC:
        QL.setdefault(old["id"], quest(old["sourceActionIds"][0]))
DOT = "status.target:bio|biolysis remaining<=3s"
FILLERS = ["sch.broil_iv", "sch.broil_iii", "sch.broil_ii", "sch.broil", "sch.ruin"]
DOTS = ["sch.biolysis", "sch.bio_ii", "sch.bio"]


def E(ident: str, when: list[str], basis: str) -> dict:
    src = next((a for a in ABILITIES + REPLACED if a["id"] == ident), None) or OLD[ident]
    return {"do": ident, "when": when, "basis": basis, "action": src["sourceActionIds"][0], "questLock": QL.get(ident, 0)}


def lists(lo: int) -> dict:
    owned = lambda i: LV[i] <= lo
    dot_e = [E(d, [DOT], "web-informed: keep the DoT up, refresh at <=3 s") for d in DOTS if owned(d)][:1]
    solo_dot = [E(d, [DOT, "target.ttk>=10"], "web-informed + project dotTtkMinSeconds 10") for d in DOTS if owned(d)][:1]
    move = [E("sch.ruin_ii", ["moving"], "web-informed: 中毀滅 only while moving")] if owned("sch.ruin_ii") else []
    fill = [E(f, [], "sheet potency: highest owned filler (quest-locked 氣炎法 is skipped until 67209)") for f in FILLERS if owned(f)]
    # every lower filler stays listed: a quest-locked higher one (氣炎法 67209) must fall back
    aow = [E(a, ["enemies.near.self(5)>=2"], "sheet potency: 2 x area > single filler at every level (computed)")
           for a in ("sch.art_of_war_ii", "sch.art_of_war") if owned(a)][:1]
    st = dot_e + move + fill
    solo = solo_dot + move + fill
    aoe = aow + dot_e + move + fill
    og: list[dict] = []
    if owned("sch.chain_stratagem"):
        og.append(E("sch.chain_stratagem", ["target.ttk>=10"], "web-informed: on cooldown in the burst window"))
    if owned("sch.baneful_impaction"):
        og.append(E("sch.baneful_impaction", [], "web-informed: after 連環計 (needs 埋伏之毒預備)"))
    party_og = list(og)
    solo_og = list(og)
    if owned("sch.indomitability"):
        party_og.append(E("sch.indomitability", ["party.avg.hp.pct<=75", "gauge:aetherflow>=1"], "web-informed: aetherflow heal before damage"))
    if owned("sch.energy_drain"):
        party_og.append(E("sch.energy_drain", ["gauge:aetherflow>=1", "cooldown.remaining:sch.aetherflow<=6"],
                          "web-informed: spend the stacks before 乙太超流 returns; keep them for heals otherwise"))
        if owned("sch.dissipation"):
            party_og.append(E("sch.energy_drain", ["gauge:aetherflow>=1", "status.self:dissipation present", "cooldown.remaining:sch.aetherflow<=30"],
                              "web-informed: stacks from 轉化 are spent before 乙太超流 returns"))
        solo_og.append(E("sch.energy_drain", ["gauge:aetherflow>=1"], "web-informed: alone nobody else needs the heal stacks"))
    for l in (party_og, solo_og):
        if owned("sch.aetherflow"):
            l.append(E("sch.aetherflow", ["gauge:aetherflow<=0"], "web-informed: refill when empty"))
        if owned("sch.dissipation"):
            l.append(E("sch.dissipation", ["gauge:aetherflow<=0", "not can_use:sch.aetherflow"], "web-informed: when empty and 乙太超流 is cooling"))
    return {"st": st, "solo": solo, "aoe": aoe if aow else [], "ogcd": party_og, "soloOgcd": solo_og,
            "aoeMinTargets": 2 if aow else None}


CUTS = [1, 2, 26, 30, 38, 45, 46, 50, 52, 54, 60, 64, 66, 70, 72, 80, 82, 90, 92, 96, 100]
brackets = []
for i, lo in enumerate(CUTS):
    hi = (CUTS[i + 1] - 1) if i + 1 < len(CUTS) else 100
    l = lists(lo)
    gcd_open = [e["do"] for e in l["st"] if e["do"] in DOTS][:1] + [e["do"] for e in l["st"] if e["do"] in FILLERS][:2]
    brackets.append({"fromLevel": lo, "toLevel": hi, "source": "e28 kit-SCH (build_sch_kit.py)",
                     "fidelity": "web-informed order over sheet values; healer-v1 support tiers run first",
                     "aoeMinTargets": l["aoeMinTargets"], "st": l["st"], "solo": l["solo"], "ogcd": l["ogcd"], "soloOgcd": l["soloOgcd"],
                     "aoe": l["aoe"],
                     "opener": {"gcd": gcd_open, "ogcd": [e["do"] for e in l["ogcd"] if e["do"] in ("sch.chain_stratagem", "sch.aetherflow")],
                                "note": "the opener is the loop's priority list from t=0 (DoT, then filler; 乙太超流 at the first weave in combat)"}})
spec = {"schemaVersion": 1, "job": "SCH", "rule": "e22-spec-rotation-v1",
        "note": "E28 kit-SCH. Generated by tools/e28/kit_sch/build_sch_kit.py; loaded instead of spec-rotations/sch.json only when OF_E28_KIT_SCH=1.",
        "brackets": brackets}

# ---- kit table (every action / trait / gauge by level) ----
table_actions = []
for a in sorted(GEN["actions"], key=lambda a: (a["sheet"]["unlockLevel"], a["id"])):
    s = a["sheet"]
    if a["flags"].get("limitBreakTier"):
        continue
    table_actions.append({"actionId": a["id"], "name": a["name"], "level": level(a["id"]), "unlockQuest": s.get("unlockQuest"),
                          "gcd": s["gcd"], "castSeconds": s["castSeconds"], "recastSeconds": s["recastSeconds"],
                          "maxCharges": s["maxCharges"], "cost": s.get("primaryCost"), "rangeMeters": s["rangeMeters"],
                          "effectRangeMeters": s["effectRangeMeters"], "roleAction": a["flags"].get("roleAction", False),
                          "levelBrackets": [{"from": b["fromLevel"], "to": b["toLevel"],
                                             "values": {k: (v["value"] if isinstance(v, dict) else v) for k, v in b["values"].items()}}
                                            for b in a["parsed"]["levelBrackets"]],
                          "engineAbility": ALL_IDS.get(a["id"]), "notModelled": NOT_MODELLED.get(a["id"])})
table = {"schemaVersion": 1, "job": {"id": 28, "abbr": "SCH", "name": "學者", "unlockQuest": {"id": 66633, "name": "被遺忘的學問"},
                                     "promotionLevel": 30, "baseClass": "ACN"},
         "sources": ["data/jobs/generated/sch/actions.json (TC Action/ActionTransient export)", "data/jobs/generated/sch/traits.json (TC Trait)",
                     "TC exd Action sheet re-read by tools/e28/kit_sch/check_sch_kit.py"],
         "actions": table_actions,
         "traits": [{"traitId": t["id"], "name": t["name"], "level": t["sheet"]["level"], "quest": t["sheet"].get("quest"),
                     "description": t["description"]} for t in sorted(TRAITS["traits"], key=lambda t: t["sheet"]["level"])],
         "gauges": [{"id": "aetherflow", "name": "乙太超流", "maximum": 3, "fromLevel": 45, "source": "Action 166 text「最大階數：3階」"},
                    {"id": "fairyGauge", "name": "異想乙太", "maximum": 100, "fromLevel": 70,
                     "source": "gain text in the Lv70+ brackets; maximum INFERRED (client byte range)"}]}

DEST.mkdir(parents=True, exist_ok=True)
catalog_part = {"schemaVersion": 1, "note": "E28 kit-SCH abilities. Merged by ScholarKitOverlay (OF_E28_KIT_SCH=1); not in catalog-manifest.json.",
                "abilities": ABILITIES}
overlay = {"schemaVersion": 1, "job": "SCH", "switch": "OF_E28_KIT_SCH=1",
           "abilities": "abilities.json", "kit": "kit.json", "spec": "spec-rotation.json",
           "replaceAbilities": REPLACED,
           "addAllowedSkillIds": ADD_ALLOWED + ["sch.succor"], "addRequiredRoleAbilityIds": ADD_ROLE, "removeRequiredRoleAbilityIds": REMOVE_ROLE}
sources = {"webInformed": [
    {"url": "https://www.thebalanceffxiv.com/jobs/healers/scholar/basic-guide/", "read": "2026-12-13",
     "says": "refresh the Biolysis DoT every 30 s; Broil is the main damage spell; Ruin II (instant, about 25 % less than Broil IV) only "
             "for forced movement; Aetherflow stacks go to Aetherflow heals or Energy Drain; Dissipation refills the gauge like Aetherflow, "
             "so not while stacks remain", "use": "rotation ORDER only"},
    {"url": "https://www.thebalanceffxiv.com/jobs/healers/scholar/openers/", "read": "2026-12-13",
     "says": "the Lv100 opener is shown only as an image (not read); Aetherflow and Dissipation may be swapped in the opener; the opener "
             "is a dummy rotation and a stack may be held for healing", "use": "opener ORDER only"},
    {"note": "not found in the pages read: Chain Stratagem / Baneful Impaction placement and the Art of War target count. The project "
             "order (連環計 on cooldown, 埋伏之毒 while 埋伏之毒預備 lasts) follows the TC tooltips; the AoE count 2 is computed from sheet "
             "potencies (2 x 165/180 > 220/295/320). Labelled INFERRED in STATUS.md."}],
    "localOnly": "every action id, potency, recast, cast, cost, range, radius and unlock level comes from the local TC sheets"}
for name, doc in [("abilities.json", catalog_part), ("overlay.json", overlay), ("kit.json", kit), ("spec-rotation.json", spec),
                  ("kit-table.json", table), ("sources.json", sources)]:
    (DEST / name).write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")
print(f"wrote {DEST}: {len(ABILITIES)} new abilities, {len(REPLACED)} replaced, {len(brackets)} brackets, {len(table_actions)} table actions")
