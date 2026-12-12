"""E28 kit-RDM generator: complete Red Mage (RDM 赤魔道士) kit data in the data/jobs formats the rules engine loads today.

Usage: python -I -B -X utf8 build_rdm_kit.py <project-root> [<out-dir>]
  reads  <root>/data/jobs/generated/rdm/{actions,traits,statuses}.json   (the local TC 7.3 sheet export)
         <root>/data/jobs/curated/drg.kit.json (outline-v1 autoRotation thresholds, copied verbatim)
         supplement table SUPPLEMENT below: Action row 37006 顯貴衝擊, read from the TC Action/ActionTransient/Status sheets (the
         generator behind data/jobs/generated skipped it: the row has ClassJob 0 and IsPlayerAction false)
  writes <out-dir> (default <root>/data/jobs/e28-kits/RDM):
    rdm-catalog.json              catalog file (job + abilities + build); add its name to catalog-manifest.json (HOOKS.md)
    curated/rdm.json              dispositions of all generated actions, pool entries, strategy brackets
    curated/rdm.kit.json          autoRotation (outline-v1), level bindings (potency tables), gauges, all traits
    strategies/rdm.json           planner strategy file (legacy selector steps; the spec rotation drives RDM)
    spec-rotations/rdm.json       level-bracketed automatic rotation (single target, AoE, oGCD)
    ownership-by-level.json       what the job owns at each level 1-100 (actions, traits, gauges), with sheet rows
    sheet-supplement.json         the sheet rows the generated export lacks (37006)
Every action id, potency, recast, cast time, cost and unlock level comes from the local sheet export. Rotation ORDER is
'web-informed' (data/jobs/rotations/rdm.json sources S4 The Balance basic guide, S5 leveling guide, S6 Game8 Lv90 page, recorded by an
earlier lane; this lane did not re-fetch them). No sheet value is taken from the web.
"""
import json, os, sys

ROOT = os.path.abspath(sys.argv[1])
OUT = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.path.join(ROOT, "data", "jobs", "e28-kits", "RDM")
GEN = os.path.join(ROOT, "data", "jobs", "generated", "rdm")
ACT = {a["id"]: a for a in json.load(open(os.path.join(GEN, "actions.json"), encoding="utf-8"))["actions"]}
TRAITS = json.load(open(os.path.join(GEN, "traits.json"), encoding="utf-8"))["traits"]
STAT = {s["id"]: s for s in json.load(open(os.path.join(GEN, "statuses.json"), encoding="utf-8"))["statuses"]}

# Action 37006 read from the local TC sheets (Action row, ActionTransient text, ActionProcStatus 180 -> Status 3877). MEASURED 2026-12-13.
SUPPLEMENT = {
    "id": 37006, "name": "顯貴衝擊", "unlockLevel": 96, "iconId": 3243, "classJobCategory": 112, "actionCategory": "魔法",
    "castSeconds": 0.0, "recastSeconds": 2.5, "gcd": True, "castType": 2, "rangeMeters": 25, "effectRangeMeters": 5,
    "primaryCost": {"type": 3, "value": 4}, "secondaryCost": {"type": 32, "value": 3877},
    "potency": 600, "secondaryTargetReduction": 0.55, "gaugeGain": {"white": 3, "black": 3}, "requiresStatusId": 3877,
    "text": "對目標及其周圍的敵人發動無屬性範圍魔法攻擊　威力：600；攻擊複數敵人時，對目標之外的敵人威力降低55%；追加效果：獲得3點黑魔元與3點白魔元；發動條件：顯貴衝擊預備狀態中；※該技能無法設置到快速鍵；滿足發動條件後，激盪和衝擊變為顯貴衝擊",
    "provenance": "TC Action row 37006 re-read 2026-12-13 with tools/job_audit/_skilldefs_sheets.load (ClassJobLevel 96, Icon 3243, CastType 2, Range 25, EffectRange 5, PrimaryCostType 3 value 4, "
                  "SecondaryCostType 32 value 3877, Recast100ms 25, Cast100ms 0, CooldownGroup 58, ClassJobCategory 112, ClassJob 0, IsPlayerAction false) + ActionTransient 37006 text; "
                  "Status 3877 顯貴衝擊預備 (Action 7518 促進 Lv96 trait 621). It is the ONLY Action row with ClassJobCategory 112 (赤魔道士), level > 0, a name, and no entry in generated/rdm "
                  "(measured by that script). Why the generator skipped it (ClassJob 0 / IsPlayerAction false) is INFERRED.",
}

def values(aid, key):
    out = []
    for b in ACT[aid]["parsed"]["levelBrackets"]:
        v = b["values"].get(key)
        if v is not None: out.append((b["fromLevel"], v["value"] if isinstance(v, dict) else v))
    return out
def sheet(aid): return ACT[aid]["sheet"]
def ulevel(aid): return SUPPLEMENT["unlockLevel"] if aid == 37006 else sheet(aid)["unlockLevel"]
def first(aid, key): return values(aid, key)[0][1]
def mp(aid):
    pc = sheet(aid)["primaryCost"]
    return pc["value"] * 100 if pc and pc["type"] == 3 else 0

W, B, S, L = "whiteMana", "blackMana", "manaStacks", "whiteLower"

def status(sid, key, **kw):
    # Status rows missing from generated/rdm/statuses.json (1238 促進, 1249 連續魔法) are named from the Status sheet (read 2026-12-13).
    name = STAT[sid]["name"] if sid in STAT else {1238: "促進", 1249: "連續魔法"}[sid]
    d = {"id": key, "name": name, "sourceStatusId": sid}
    d.update(kw); return d
def internal(key, seconds=30, **kw):
    """Engine-internal chain/combo state (no sourceStatusId; the OriginalFront status relay forwards only statuses that carry a TC id, Program.cs:3207, read from code only). rdmChain: cleared by any other GCD (RedMageKit.cs)."""
    d = {"id": key, "name": key, "target": "self", "seconds": seconds, "internal": True, "rdmChain": True}
    d.update(kw); return d
def verfire_ready(chance=None, seconds=30, fromLevel=None):
    d = status(1234, "verfire_ready", target="self", seconds=seconds)
    if chance is not None: d["chance"] = chance
    if fromLevel: d["fromLevel"] = fromLevel
    return d
def verstone_ready(chance=None, seconds=30, fromLevel=None):
    d = status(1235, "verstone_ready", target="self", seconds=seconds)
    if chance is not None: d["chance"] = chance
    if fromLevel: d["fromLevel"] = fromLevel
    return d
# Dualcast: sheet Trait 216 連續魔法 (Lv1, 15 s). The Status row id 1249 is the first row named 連續魔法 (INFERRED; 1378/1393/1798 also carry the name).
DUALCAST = {"id": "dualcast", "name": "連續魔法", "sourceStatusId": 1249, "target": "self", "seconds": 15, "stacks": 1}

A = []
def add(key, aid, cat, gameplay, tags=(), family=None, role=False, pool=False, project=None, replaces=(), name=None, level=None, icon=None):
    A.append(dict(key=key, aid=aid, cat=cat, gameplay=gameplay, tags=list(tags), family=family, role=role, pool=pool, project=project,
                  replaces=list(replaces), name=name, level=level, icon=icon))

def spell(aid, extra=None, element="unaspected", **kw):
    g = {"element": element, "potency": first(aid, "potency"), "rangeMeters": 25, "castSeconds": sheet(aid)["castSeconds"]}
    if mp(aid): g["manaCost"] = mp(aid)
    g.update(extra or {}); g.update(kw); return g
def melee_ws(aid, extra=None, **kw):
    g = {"element": "unaspected", "weaponskill": True, "potency": first(aid, "potency"), "rangeMeters": 3, "castSeconds": 0}
    g.update(extra or {}); g.update(kw); return g
def ogcd_attack(aid, extra=None, **kw):
    g = {"element": "physical", "ogcd": True, "potency": first(aid, "potency"), "rangeMeters": 25, "castSeconds": 0, "cooldownSeconds": sheet(aid)["recastSeconds"]}
    g.update(extra or {}); g.update(kw); return g
def ogcd_util(aid, extra=None, **kw):
    g = {"ogcd": True, "castSeconds": 0, "cooldownSeconds": sheet(aid)["recastSeconds"]}
    g.update(extra or {}); g.update(kw); return g

GAIN = lambda w=0, b=0: {k: v for k, v in ((W, w), (B, b)) if v}
ENCH = lambda w, b=None, free=True, stack=True: {"cost": {W: w, B: w if b is None else b}, **({"freeWith": "magicked_swordplay"} if free else {}), **({"stackFromLevel": 68} if stack else {})}
INSTANT_MIX = {"rdmGrantsDualcast": True}
SPOT = "Conditional action (sheet conditionalOnly): owned with its parent, never offered alone."

# ------------------------------------------------------------------ melee line (weaponskills 戰技, sheet ActionCategory 3)
add("riposte", 7504, "active", melee_ws(7504), ["physical", "melee", "combo"], "rdm.melee", pool=True)
add("enchanted_riposte", 7527, "active", melee_ws(7527, dict(gcdSeconds=sheet(7527)["recastSeconds"], rdmEnchanted=ENCH(20),
    applyStatus=internal("rdm_chain_er"))), ["magic", "melee", "combo", "enchanted"], "rdm.melee", project=SPOT)
add("zwerchhau", 7512, "active", melee_ws(7512, dict(comboAfter=["rdm.riposte", "rdm.enchanted_riposte"], comboPotency=first(7512, "comboPotency"))),
    ["physical", "melee", "combo"], "rdm.melee", pool=True)
add("enchanted_zwerchhau", 7528, "active", melee_ws(7528, dict(gcdSeconds=sheet(7528)["recastSeconds"], comboAfter=["rdm.riposte", "rdm.enchanted_riposte"],
    comboPotency=first(7528, "comboPotency"), rdmEnchanted=ENCH(15), requiresStatus="rdm_chain_er", consumesStatus="rdm_chain_er",
    applyStatus=internal("rdm_chain_ez"))), ["magic", "melee", "combo", "enchanted"], "rdm.melee", project=SPOT)
add("redoublement", 7516, "active", melee_ws(7516, dict(comboAfter=["rdm.zwerchhau", "rdm.enchanted_zwerchhau"], comboPotency=first(7516, "comboPotency"))),
    ["physical", "melee", "combo"], "rdm.melee", pool=True)
add("enchanted_redoublement", 7529, "active", melee_ws(7529, dict(gcdSeconds=sheet(7529)["recastSeconds"], comboAfter="rdm.enchanted_zwerchhau",
    comboPotency=first(7529, "comboPotency"), rdmEnchanted=ENCH(15), requiresStatus="rdm_chain_ez", consumesStatus="rdm_chain_ez")),
    ["magic", "melee", "combo", "enchanted"], "rdm.melee", project=SPOT)
CONE = dict(areaCenteredOnCaster=True, radiusMeters=8, rangeMeters=0)
add("moulinet", 7513, "active", melee_ws(7513, CONE), ["physical", "melee", "area"], "rdm.area", pool=True)
add("enchanted_moulinet", 7530, "active", melee_ws(7530, dict(CONE, gcdSeconds=sheet(7530)["recastSeconds"], rdmEnchanted=ENCH(20),
    applyStatus=internal("rdm_chain_m1"))), ["magic", "melee", "area", "enchanted"], "rdm.area", project=SPOT)
add("enchanted_moulinet_ii", 37002, "active", melee_ws(37002, dict(CONE, gcdSeconds=sheet(37002)["recastSeconds"], rdmEnchanted=ENCH(15),
    requiresStatus="rdm_chain_m1", consumesStatus="rdm_chain_m1", applyStatus=internal("rdm_chain_m2"))), ["magic", "melee", "area", "enchanted"], "rdm.area", project=SPOT)
add("enchanted_moulinet_iii", 37003, "active", melee_ws(37003, dict(CONE, gcdSeconds=sheet(37003)["recastSeconds"], rdmEnchanted=ENCH(15),
    requiresStatus="rdm_chain_m2", consumesStatus="rdm_chain_m2")), ["magic", "melee", "area", "enchanted"], "rdm.area", project=SPOT)
add("reprise", 16529, "active", melee_ws(16529, dict(preservesCombo=True)), ["physical", "melee"], "rdm.reprise", pool=True)
add("enchanted_reprise", 16528, "active", melee_ws(16528, dict(rangeMeters=25, preservesCombo=True, rdmEnchanted=ENCH(5, free=False, stack=False))),
    ["magic", "ranged", "enchanted"], "rdm.reprise", project=SPOT)

# ------------------------------------------------------------------ spells 魔法
add("jolt", 7503, "active", spell(7503, dict(gaugeGain=GAIN(2, 2), **INSTANT_MIX)), ["magic", "ranged", "filler"], "rdm.jolt", pool=True)
add("jolt_ii", 7524, "evolution", spell(7524, dict(gaugeGain=GAIN(2, 2), **INSTANT_MIX)), ["magic", "ranged", "filler"], "rdm.jolt",
    project="Evolution of 搖盪 by trait 195 搖盪效果提高 (Lv62).", replaces=["rdm.jolt"])
add("jolt_iii", 37004, "evolution", spell(37004, dict(gaugeGain=GAIN(2, 2), **INSTANT_MIX)), ["magic", "ranged", "filler"], "rdm.jolt",
    project="Evolution of 震盪 by trait 484 赤魔法精通III (Lv84).", replaces=["rdm.jolt_ii"])
VT = lambda lvl: dict(procStatus=verfire_ready(0.5, fromLevel=26), gaugeGain=GAIN(b=6), rdmAcceleratable=True, rdmReplacedByFinisher=True, **INSTANT_MIX)
VA = lambda lvl: dict(procStatus=verstone_ready(0.5, fromLevel=30), gaugeGain=GAIN(w=6), rdmAcceleratable=True, rdmReplacedByFinisher=True, **INSTANT_MIX)
add("verthunder", 7505, "active", spell(7505, VT(0), element="thunder"), ["magic", "ranged", "thunder"], "rdm.verthunder", pool=True)
add("veraero", 7507, "active", spell(7507, VA(0), element="wind"), ["magic", "ranged", "wind"], "rdm.veraero", pool=True)
add("verthunder_iii", 25855, "evolution", spell(25855, VT(0), element="thunder"), ["magic", "ranged", "thunder"], "rdm.verthunder",
    project="Evolution of 赤雷電 by trait 483 赤魔法精通II (Lv82).", replaces=["rdm.verthunder"])
add("veraero_iii", 25856, "evolution", spell(25856, VA(0), element="wind"), ["magic", "ranged", "wind"], "rdm.veraero",
    project="Evolution of 赤勁風 by trait 483 赤魔法精通II (Lv82).", replaces=["rdm.veraero"])
add("verthunder_ii", 16524, "active", spell(16524, dict(radiusMeters=5, secondaryTargetMultiplier=1, gaugeGain=GAIN(b=7), rdmReplacedByFinisher=True, **INSTANT_MIX), element="thunder"),
    ["magic", "ranged", "thunder", "area"], "rdm.verthunder_ii", pool=True)
add("veraero_ii", 16525, "active", spell(16525, dict(radiusMeters=5, secondaryTargetMultiplier=1, gaugeGain=GAIN(w=7), rdmReplacedByFinisher=True, **INSTANT_MIX), element="wind"),
    ["magic", "ranged", "wind", "area"], "rdm.verthunder_ii", pool=True)
add("verfire", 7510, "active", spell(7510, dict(requiresStatus="verfire_ready", consumesStatus="verfire_ready", gaugeGain=GAIN(b=5), **INSTANT_MIX)),
    ["magic", "ranged", "proc"], "rdm.proc", pool=True)
add("verstone", 7511, "active", spell(7511, dict(requiresStatus="verstone_ready", consumesStatus="verstone_ready", gaugeGain=GAIN(w=5), **INSTANT_MIX), element="earth"),
    ["magic", "ranged", "proc"], "rdm.proc", pool=True)
add("scatter", 7509, "active", spell(7509, dict(radiusMeters=5, secondaryTargetMultiplier=1, gaugeGain=GAIN(3, 3), rdmAcceleratable=True, **INSTANT_MIX)),
    ["magic", "ranged", "area"], "rdm.scatter", pool=True)
add("impact", 16526, "evolution", spell(16526, dict(radiusMeters=5, secondaryTargetMultiplier=1, gaugeGain=GAIN(3, 3), rdmAcceleratable=True, **INSTANT_MIX)),
    ["magic", "ranged", "area"], "rdm.scatter", project="Evolution of 散碎 by trait 303 散碎精通 (Lv66).", replaces=["rdm.scatter"])
FIN = dict(radiusMeters=5, secondaryTargetMultiplier=0.45, castSeconds=0)  # sheet: secondary targets take 55% less
add("verflare", 7525, "active", spell(7525, dict(FIN, gaugeCost={S: 3}, gaugeGain=GAIN(b=11), procStatus=verfire_ready(0.2, fromLevel=68),
    rdmFinisherProc={"status": "verfire_ready", "when": "whiteOverBlack"}, applyStatus=internal("rdm_chain_finisher")), element="unaspected"),
    ["magic", "ranged", "area", "finisher"], "rdm.finisher", project=SPOT)
add("verholy", 7526, "active", spell(7526, dict(FIN, gaugeCost={S: 3}, gaugeGain=GAIN(w=11), procStatus=verstone_ready(0.2, fromLevel=70),
    rdmFinisherProc={"status": "verstone_ready", "when": "blackOverWhite"}, applyStatus=internal("rdm_chain_finisher")), element="unaspected"),
    ["magic", "ranged", "area", "finisher"], "rdm.finisher", project=SPOT)
add("scorch", 16530, "active", spell(16530, dict(FIN, gaugeGain=GAIN(4, 4), requiresStatus="rdm_chain_finisher", consumesStatus="rdm_chain_finisher",
    applyStatus=internal("rdm_chain_scorch"))), ["magic", "ranged", "area", "finisher"], "rdm.finisher", project=SPOT)
add("resolution", 25858, "active", spell(25858, dict(FIN, gaugeGain=GAIN(4, 4), requiresStatus="rdm_chain_scorch", consumesStatus="rdm_chain_scorch")),
    ["magic", "ranged", "area", "finisher"], "rdm.finisher", project=SPOT)
GI = SUPPLEMENT
add("grand_impact", 37006, "active", {"element": "unaspected", "potency": GI["potency"], "rangeMeters": 25, "castSeconds": 0, "manaCost": GI["primaryCost"]["value"] * 100,
    "radiusMeters": 5, "secondaryTargetMultiplier": 0.45, "gaugeGain": GAIN(3, 3), "requiresStatus": "grand_impact_ready", "consumesStatus": "grand_impact_ready"},
    ["magic", "ranged", "area", "proc"], "rdm.scatter", project="Conditional action (Action row 37006, absent from the generated export; see sheet-supplement.json): owned with its parent 促進.",
    name=GI["name"], level=GI["unlockLevel"], icon=GI["iconId"])
add("vercure", 7514, "active", {"healPotency": first(7514, "healPotency"), "rangeMeters": 30, "castSeconds": sheet(7514)["castSeconds"], "manaCost": mp(7514)},
    ["magic", "heal"], "rdm.heal", project="Original-kit heal spell (赤療傷); never in the AI damage rotation.")
add("verraise", 7523, "active", {"raise": True, "rangeMeters": 30, "castSeconds": sheet(7523)["castSeconds"], "manaCost": mp(7523)}, ["magic", "raise"], "rdm.raise",
    project="Original-kit raise (赤復活); AI raise logic for non-healers is not part of this kit.")

# ------------------------------------------------------------------ abilities 能力
add("corps_a_corps", 7506, "active", ogcd_attack(7506, dict(maxCharges=2, cooldownGroup="rdm.corps_a_corps", gapCloser=True, gapCloserStopMeters=2)),
    ["physical", "melee", "movement"], "rdm.dash", pool=True)
add("engagement", 16527, "active", ogcd_attack(16527, dict(rangeMeters=3, maxCharges=2, cooldownGroup="rdm.engagement")), ["physical", "melee"], "rdm.engagement", pool=True)
add("displacement", 7515, "active", ogcd_attack(7515, dict(rangeMeters=5, maxCharges=2, cooldownGroup="rdm.engagement")), ["physical", "melee", "movement"], "rdm.engagement",
    project="Shares charges with 交劍; the 15 m backstep is not modelled (engine gap), the AI uses 交劍 instead.")
add("fleche", 7517, "active", ogcd_attack(7517), ["physical", "ranged"], "rdm.fleche", pool=True)
add("contre_sixte", 7519, "active", ogcd_attack(7519, dict(radiusMeters=6, secondaryTargetMultiplier=1, cooldownByPermanentLevel={"74": 35})), ["physical", "ranged", "area"], "rdm.contre_sixte", pool=True)
add("embolden", 7520, "active", ogcd_util(7520, dict(applyStatus=[
    status(1297, "embolden", target="party", radiusMeters=30, seconds=first(7520, "duration.unattached"), damageDealtMultiplier=1.05),
    status(3876, "vice_of_thorns_ready", target="self", seconds=30, fromLevel=92)])),
    ["buff", "burst"], "rdm.burst", pool=True)
add("acceleration", 7518, "active", ogcd_util(7518, dict(maxCharges=1, chargesByPermanentLevel={"88": 2}, cooldownGroup="rdm.acceleration", applyStatus=[
    status(1238, "acceleration", target="self", seconds=first(7518, "duration.unattached"), stacks=1),
    status(3877, "grand_impact_ready", target="self", seconds=30, fromLevel=96)])), ["buff", "instant-cast"], "rdm.acceleration", pool=True)
add("manafication", 7521, "active", ogcd_util(7521, dict(cooldownByPermanentLevel={"78": 110}, rdmBreaksCombo=True, applyStatus=[
    status(3875, "magicked_swordplay", target="self", seconds=first(7521, "duration.魔法劍術"), stacks=3),
    status(1971, "manafication", target="self", seconds=30, stacks=5, stacksByLevel={"78": 5, "90": 6}, fromLevel=78, damageDealtMultiplier=1.05,
           onExhaust=status(3878, "prefulgence_ready", target="self", seconds=30, fromLevel=100))])), ["buff", "burst", "gauge"], "rdm.burst", pool=True)
add("vice_of_thorns", 37005, "active", ogcd_attack(37005, dict(element="unaspected", radiusMeters=5, secondaryTargetMultiplier=0.45, requiresStatus="vice_of_thorns_ready",
    consumesStatus="vice_of_thorns_ready")), ["magic", "ranged", "area", "burst"], "rdm.burst", project=SPOT + " Replaces 鼓勵 on the bar while 荊棘環繞預備 is up.")
add("prefulgence", 37007, "active", ogcd_attack(37007, dict(element="unaspected", radiusMeters=5, secondaryTargetMultiplier=0.45, requiresStatus="prefulgence_ready",
    consumesStatus="prefulgence_ready")), ["magic", "ranged", "area", "burst"], "rdm.burst", project=SPOT + " Replaces 魔元化 on the bar while 光芒四射預備 is up.")
add("magick_barrier", 25857, "active", ogcd_util(25857, dict(applyStatus=status(2707, "magick_barrier", target="party", radiusMeters=30, seconds=first(25857, "duration.抗死"),
    damageTakenMultiplierMagic=0.9, healingReceivedMultiplier=1.05))), ["defense", "party"], "rdm.barrier",
    project="Party magic mitigation; the engine has no magic/physical split, so only metadata keys carry it (OPEN).")

# ------------------------------------------------------------------ role actions (same shape as caster.* / healer.* in the THM and CNJ catalogs)
add("addle", 7560, "tactical", {"roleEffect": "addle", "manualIntervention": True, "cooldownSeconds": sheet(7560)["recastSeconds"], "durationSeconds": first(7560, "duration.昏亂"),
    "durationByPermanentLevel": {"98": 15}}, ["tactical", "mitigation"], role=True)
add("sleep", 25880, "tactical", {"roleEffect": "sleep", "manualIntervention": True, "rangeMeters": 30, "castSeconds": sheet(25880)["castSeconds"], "manaCost": mp(25880),
    "durationSeconds": 30}, ["tactical", "control"], role=True)
add("lucid_dreaming", 7562, "tactical", {"roleEffect": "lucid", "manualIntervention": True, "cooldownSeconds": sheet(7562)["recastSeconds"], "durationSeconds": first(7562, "duration.醒夢")},
    ["mana", "recovery"], role=True)
add("swiftcast", 7561, "tactical", {"roleEffect": "swiftcast", "manualIntervention": True, "cooldownSeconds": sheet(7561)["recastSeconds"], "durationSeconds": first(7561, "duration.即刻詠唱"),
    "cooldownByPermanentLevel": {"94": 40}}, ["mobile", "instant-cast"], role=True)
add("surecast", 7559, "tactical", {"roleEffect": "surecast", "manualIntervention": True, "cooldownSeconds": sheet(7559)["recastSeconds"], "durationSeconds": first(7559, "duration.沉穩詠唱")},
    ["survival", "knockback"], role=True)

def _text(kind, i):
    if kind == "a": return "\n".join(b.get("text", "") for b in ACT[i]["parsed"]["levelBrackets"])
    return next(t["description"] for t in TRAITS if t["id"] == i)
# every hand-typed number below must appear in the local sheet text of the action/trait it comes from (generation fails otherwise)
for kind, i, sub in [
    ("a", 7527, "黑魔元、白魔元各20點"), ("a", 7528, "黑魔元、白魔元各15點"), ("a", 7529, "黑魔元、白魔元各15點"), ("a", 7530, "黑魔元、白魔元各20點"),
    ("a", 37002, "黑魔元、白魔元各15點"), ("a", 37003, "黑魔元、白魔元各15點"), ("a", 16528, "5點"), ("a", 7527, "1階魔元集"),
    ("a", 7503, "獲得2點黑魔元與2點白魔元"), ("a", 7524, "獲得2點黑魔元與2點白魔元"), ("a", 37004, "獲得2點黑魔元與2點白魔元"),
    ("a", 7505, "獲得6點黑魔元"), ("a", 7507, "獲得6點白魔元"), ("a", 25855, "獲得6點黑魔元"), ("a", 25856, "獲得6點白魔元"),
    ("a", 16524, "獲得7點黑魔元"), ("a", 16525, "獲得7點白魔元"), ("a", 7510, "獲得5點黑魔元"), ("a", 7511, "獲得5點白魔元"),
    ("a", 7509, "獲得3點黑魔元與3點白魔元"), ("a", 16526, "獲得3點黑魔元與3點白魔元"), ("a", 7525, "獲得11點黑魔元"), ("a", 7526, "獲得11點白魔元"),
    ("a", 16530, "獲得4點黑魔元與4點白魔元"), ("a", 25858, "獲得4點黑魔元與4點白魔元"), ("a", 7505, "發動機率50%"), ("a", 7507, "發動機率50%"),
    ("a", 7525, "20%"), ("a", 7526, "20%"), ("a", 7521, "3階的魔法劍術"), ("a", 7521, "此技能會中斷連擊"), ("a", 7518, "持續時間：20秒"),
    ("t", 306, "冷卻時間縮短到35秒"), ("t", 305, "110秒"), ("t", 644, "40秒"), ("t", 643, "15秒"), ("t", 486, "6"), ("t", 485, "2"),
    ("t", 482, "3階"), ("t", 216, "15秒"), ("t", 620, "荊棘環繞"), ("t", 621, "顯貴衝擊"), ("t", 622, "光芒四射")]:
    assert sub in _text(kind, i), f"sheet text of {kind}{i} lacks {sub!r}"

BYKEY = {a["key"]: a for a in A}
IMPL = {a["aid"]: a for a in A}
def abil_id(key): return "rdm." + key
def aname(a): return a["name"] or ACT[a["aid"]]["name"]
def alevel(a): return a["level"] if a["level"] is not None else sheet(a["aid"])["unlockLevel"]
def aicon(a): return a["icon"] if a["icon"] is not None else sheet(a["aid"])["icon"]["id"]

def ability_json(a):
    o = {"id": abil_id(a["key"]), "name": aname(a), "sourceActionIds": [a["aid"]], "sourceUnlockLevel": alevel(a), "iconId": aicon(a),
         "minPermanentLevel": alevel(a), "category": a["cat"], "jobIds": ["RDM"]}
    if a["family"]: o["familyId"] = a["family"]
    o["tags"] = a["tags"]
    if a["replaces"]: o["replaces"] = list(a["replaces"])
    o["gameplay"] = a["gameplay"]
    return o

BIND = []
for a in A:
    aid = a["aid"]
    if aid == 37006: continue
    keys = {}
    if len(values(aid, "potency")) >= 1 and a["gameplay"].get("potency"): keys["potency"] = "potency"
    if values(aid, "comboPotency") and a["gameplay"].get("comboPotency"): keys["comboPotency"] = "comboPotency"
    if values(aid, "healPotency") and a["gameplay"].get("healPotency"): keys["healPotency"] = "healPotency"
    if keys: BIND.append({"abilityId": abil_id(a["key"]), "actionId": aid, "keys": keys})

role_keys = [a["key"] for a in A if a["role"]]
job = {"id": "RDM", "name": "赤魔道士", "partyRole": "damage", "sourceClassJobId": 35, "progressionTrackId": "RDM", "promotionLevel": 50,
       "requiredUnlocks": ["jobquest.68112"], "manaPerThreeSeconds": 200,
       "requiredRoleAbilityIds": [abil_id(k) for k in role_keys], "allowedSkillIds": [abil_id(a["key"]) for a in A]}
build = {"id": "rdm.foundation", "name": "赤魔道士・基礎", "jobIds": ["RDM"], "startingAbilityIds": ["rdm.jolt", "rdm.verthunder"],
         "preferredTags": ["magic", "ranged"], "preferredFamilyIds": ["rdm.jolt", "rdm.melee"], "abilityPriority": ["rdm.verthunder", "rdm.jolt"],
         "approachDistance": 12, "burstPolicy": "contextual"}
catalog = {
    "schemaVersion": 1, "sourceClientVersion": "2026.11.05.0000.0000",
    "reference": "local TC Action/Trait/Status sheets via data/jobs/generated/rdm (E28 kit-RDM)",
    "scope": "TC ClassJob 35 (RDM 赤魔道士). Names, icons, unlock levels, recasts, costs and potencies from the TC sheet export. RDM is unlocked at Lv50 by quest 68112 "
             "成為赤魔道士 (data/jobs/job-quests.json, StartingLevel 50); every action with sheet level <= the character level is owned at that point. "
             "Action 37006 顯貴衝擊 is read from the Action sheet directly (sheet-supplement.json). Engine-internal chain statuses (id rdm_chain_*, sourceStatusId 0) model the "
             "enchanted melee chain and the 赤火光/赤神聖 -> 焦熱 -> 決斷 chain; the derived gauge whiteLower (1 when 白魔元 < 黑魔元) lets the spec compare the two gauges.",
    "jobs": [job], "abilities": [ability_json(a) for a in A], "builds": [build],
}

# ------------------------------------------------------------------ curated
LB = {203: 1, 204: 2, 7862: 3}
disp = []
for aid in sorted(ACT, key=lambda i: (sheet(i)["unlockLevel"], i)):
    x = ACT[aid]; lvl = sheet(aid)["unlockLevel"]; ev = f"TC Action.ClassJobLevel {lvl}; generated classJobCategory-flag"
    if aid in LB or x["flags"].get("limitBreakTier"):
        disp.append({"actionId": aid, "name": x["name"], "disposition": "not-applicable", "reason": f"Limit break tier {x['flags'].get('limitBreakTier')}; belongs to the shared party limit-break system, not the job kit.", "evidence": ev}); continue
    a = IMPL.get(aid)
    if a is None:
        disp.append({"actionId": aid, "name": x["name"], "disposition": "not-applicable", "reason": "Not implemented by this kit (no engine behaviour).", "evidence": ev}); continue
    if a["role"]:
        disp.append({"actionId": aid, "name": x["name"], "disposition": "tactical", "reason": f"Implemented as {abil_id(a['key'])}; a granted role action used by the kit and the AI, not a draft card.", "evidence": ev}); continue
    if a["pool"]:
        disp.append({"actionId": aid, "name": x["name"], "disposition": "keep", "reason": f"Implemented as {abil_id(a['key'])} and owned at its sheet unlock level.", "evidence": ev}); continue
    if a["replaces"]:
        old = BYKEY[a["replaces"][0].split(".")[1]]["aid"]
        disp.append({"actionId": aid, "name": x["name"], "disposition": "evolve", "evolvesFrom": old, "reason": f"Implemented as {abil_id(a['key'])}; replaces {ACT[old]['name']} by its Lv{lvl} trait.", "evidence": ev}); continue
    disp.append({"actionId": aid, "name": x["name"], "disposition": "innate", "reason": f"Implemented as {abil_id(a['key'])}; owned with the job by level (project ability, not a draft card).", "evidence": ev})
pool_entries = [{"actionId": a["aid"], "reason": f"{ACT[a['aid']]['name']} {a['aid']} is implemented by {abil_id(a['key'])}.", "minPermanentLevel": alevel(a), "recommendedBuilds": []}
                for a in sorted(A, key=lambda a: (alevel(a), a["aid"])) if a["pool"]]
BR = [(50, 51), (52, 59), (60, 67), (68, 69), (70, 79), (80, 89), (90, 99), (100, 100)]
curated_br = [(1, 49)] + BR
curated = {
    "schemaVersion": 1, "job": "RDM", "generatedFrom": {"file": "data/jobs/generated/rdm/actions.json"}, "curationStatus": "reviewed",
    "notes": "E28 kit-RDM. Skills open by level (every sheet row keeps its TC unlock level). The Roguelike draft is cancelled (owner 2026-12-08); the pool entries only satisfy the loader.",
    "dispositions": disp, "draftPool": {"entries": pool_entries}, "adaptedValues": [],
    "externalValues": [
        {"subject": "resource.whiteMana/blackMana", "gameplayKey": "maximum", "value": 100, "source": "Not in any local sheet (resources.json lists the cap as needing a guide). The game gauge is 0-100; every enchanted cost/threshold in the sheet (20/15/15, 50 to chain) fits a 100 cap. web-informed, INFERRED.", "status": "adopted"},
        {"subject": "status.dualcast", "gameplayKey": "applyStatus", "value": 15, "source": "Trait 216 連續魔法: 持續時間：15秒 (sheet). Status row id 1249 is the first row of that name (INFERRED).", "status": "adopted"},
        {"subject": "status.rdm_chain_*", "gameplayKey": "applyStatus", "value": 30, "source": "Engine-internal combo-state statuses (sourceStatusId 0). The original combo window is the engine default 30 s.", "status": "adopted"},
    ],
    "strategyBrackets": [{"fromLevel": lo, "toLevel": hi, "status": "recorded", "strategyRef": "data/jobs/e28-kits/RDM/spec-rotations/rdm.json"} for lo, hi in curated_br],
}

# ------------------------------------------------------------------ kit
TRAIT_NOTES = {
    216: "RedMageKit.cs: a hard-cast spell with rdmGrantsDualcast sets the 連續魔法 status (15 s) and one instant-cast charge; consumed by the next cast-time spell",
    200: "damage x1.1 (技能效果提高): player stat pipeline, no ability key; OPEN",
    201: "damage x1.3 (技能效果提高II): player stat pipeline, no ability key; OPEN",
    195: "rdm.jolt_ii evolution of rdm.jolt (Lv62); Verthunder/Veraero potency 360, Verfire/Verstone 300 from the level tables",
    303: "rdm.impact evolution of rdm.scatter (Lv66)",
    482: "gauge manaStacks (max 3) from Lv68: every enchanted melee hit adds one (rdmEnchanted.stackFromLevel); rdm.verflare / rdm.verholy cost 3 and replace Verthunder/Veraero (rdmReplacedByFinisher)",
    304: "Displacement/Engagement potency 180 from Lv72 (level tables)",
    306: "rdm.contre_sixte cooldownByPermanentLevel 74 -> 35 s; Verthunder II/Veraero II potency 120 (level tables)",
    305: "rdm.manafication cooldown 110 s from Lv78; status manafication (+5% damage, stacks 5) from Lv78",
    483: "rdm.verthunder_iii / rdm.veraero_iii evolutions (Lv82)",
    484: "rdm.jolt_iii evolution (Lv84) and potency raises (level tables)",
    485: "rdm.acceleration chargesByPermanentLevel 88 -> 2",
    486: "manafication stacksByLevel 90 -> 6",
    620: "rdm.embolden applyStatus vice_of_thorns_ready fromLevel 92",
    644: "rdm.swiftcast cooldownByPermanentLevel 94 -> 40 s",
    652: "potency raises from Lv94 (level tables)",
    621: "rdm.acceleration applyStatus grand_impact_ready fromLevel 96",
    643: "rdm.addle durationByPermanentLevel 98 -> 15 s",
    622: "manafication onExhaust prefulgence_ready (Lv100): RedMageKit.cs applies it when the last stack is consumed",
}
kit_traits = [{"traitId": t["id"], "name": t["name"], "level": t["sheet"]["level"], "requiredQuestId": 0, "effects": [], "note": TRAIT_NOTES.get(t["id"], "")}
              for t in sorted(TRAITS, key=lambda t: (t["sheet"]["level"], t["id"]))]
drg = json.load(open(os.path.join(ROOT, "data", "jobs", "curated", "drg.kit.json"), encoding="utf-8"))["autoRotation"]
auto = dict(drg)
auto["note"] = ("RDM uses the same outline-v1 block as the other damage kits; the damage and weave decisions come from spec-rotations/rdm.json (SpecRotation.cs), "
                "the generic loop is only the fallback. Thresholds copied verbatim from curated/drg.kit.json.")
auto["areaBreakpoints"] = [{"fromLevel": 15, "targets": 3, "source": "web-informed (data/jobs/rotations/rdm.json S4/S5): 3+ targets for the AoE spells; spec aoeMinTargets 3"}]
resources = [
    {"id": W, "name": "白魔元", "maximum": 100, "unlockLevel": 1, "kind": "gauge", "source": "TC Status/Action text 白魔元 (resources.json: gains Veraero 6, Veraero II 7, Verstone 5, Verholy 11); cap 100 web-informed, INFERRED"},
    {"id": B, "name": "黑魔元", "maximum": 100, "unlockLevel": 1, "kind": "gauge", "source": "TC Action text 黑魔元; cap 100 web-informed, INFERRED"},
    {"id": S, "name": "魔元集", "maximum": 3, "unlockLevel": 68, "kind": "stacks", "source": "TC Trait 482 魔法劍效果提高 (Lv68, 最大階數：3階)"},
    {"id": L, "name": "白魔元較低", "maximum": 1, "unlockLevel": 1, "kind": "derived", "source": "Derived by RedMageKit.cs: 1 when 白魔元 < 黑魔元. Lets the spec rotation compare the two gauges (no gauge-vs-gauge atom exists)."},
]
kit = {"schemaVersion": 1, "job": "RDM", "autoRotation": auto,
       "projectAbilities": [{"abilityId": abil_id(a["key"]), "pool": False, "reason": a["project"]} for a in A if a["project"]],
       "levelBindings": BIND, "resources": resources, "traits": kit_traits, "animationLockSeconds": 0.6}

strategy = {"schemaVersion": 1, "job": "RDM", "note": "RDM is planned by the outline-v1 model and spec-rotations/rdm.json; these default steps only satisfy the loader.",
            "brackets": [{"fromLevel": 50, "toLevel": 100, "status": "legacy", "source": "default selector order (no RDM-specific legacy planner existed)",
                          "steps": [{"selector": s} for s in ("heal-forecast", "cleanse", "acquire-target", "song", "charged-arrow", "haste-on-boss", "mitigation-on-telegraph", "barrier-when-low", "combo-heal", "area-sweep", "priority")]}]}

# ------------------------------------------------------------------ spec rotation
WEB = "web-informed"
def lock_of(key):
    a = BYKEY[key]
    return 0 if a["aid"] == 37006 else (sheet(a["aid"]).get("unlockLink") or 0)
def entry(key, when=(), basis="sheet-order"):
    a = BYKEY[key]
    e = {"do": abil_id(key), "when": list(when), "basis": basis, "action": a["aid"]}
    if lock_of(key): e["questLock"] = lock_of(key)
    return e
GONE_AT = {"jolt": 62, "jolt_ii": 84, "verthunder": 82, "veraero": 82, "scatter": 66}     # evolved away from this level on

DC, NDC = "status.self:dualcast present", "status.self:dualcast absent"
AC, NAC = "status.self:acceleration present", "status.self:acceleration absent"
BLK_LOW, WHT_LOW = f"gauge:{L}<1", f"gauge:{L}>=1"          # black <= white / white < black
STK3 = f"gauge:{S}>=3"
MELEE_OK = [f"gauge:{W}>=50", f"gauge:{B}>=50"]

def lists(lo, hi):
    def have(k): return alevel(BYKEY[k]) <= hi and GONE_AT.get(k, 999) > lo
    st, aoe, og = [], [], []
    def put(L_, k, when=(), basis="sheet-order"):
        if have(k): L_.append(entry(k, when, basis))

    # ---- single target GCD
    put(st, "resolution", ["status.self:rdm_chain_scorch present"])
    put(st, "scorch", ["status.self:rdm_chain_finisher present"])
    put(st, "verholy", [STK3, WHT_LOW], WEB)
    put(st, "verflare", [STK3], WEB)
    put(st, "enchanted_redoublement", ["status.self:rdm_chain_ez present"])
    put(st, "enchanted_zwerchhau", ["status.self:rdm_chain_er present"])
    put(st, "grand_impact", ["status.self:grand_impact_ready present"], WEB)
    put(st, "enchanted_riposte", ["status.self:magicked_swordplay present", NDC], WEB)
    put(st, "enchanted_riposte", MELEE_OK + [NDC, NAC], WEB)
    put(st, "enchanted_reprise", ["moving", NDC, NAC, f"gauge:{W}>=5", f"gauge:{B}>=5"], WEB)
    for fam_b, fam_w in (("verthunder_iii", "veraero_iii"), ("verthunder", "veraero")):
        put(st, fam_b, [AC, BLK_LOW], WEB); put(st, fam_w, [AC, WHT_LOW], WEB)
    put(st, "verfire", ["status.self:verfire_ready present", NDC, BLK_LOW], WEB)
    put(st, "verstone", ["status.self:verstone_ready present", NDC, WHT_LOW], WEB)
    for fam_b, fam_w in (("verthunder_iii", "veraero_iii"), ("verthunder", "veraero")):
        put(st, fam_b, [DC, BLK_LOW], WEB); put(st, fam_w, [DC, WHT_LOW], WEB)
    for j in ("jolt_iii", "jolt_ii", "jolt"): put(st, j, [])

    # ---- AoE GCD (3+ enemies within 5 m of the target)
    put(aoe, "resolution", ["status.self:rdm_chain_scorch present"])
    put(aoe, "scorch", ["status.self:rdm_chain_finisher present"])
    put(aoe, "verholy", [STK3, WHT_LOW], WEB)
    put(aoe, "verflare", [STK3], WEB)
    put(aoe, "enchanted_moulinet_iii", ["status.self:rdm_chain_m2 present"])
    put(aoe, "enchanted_moulinet_ii", ["status.self:rdm_chain_m1 present"])
    put(aoe, "grand_impact", ["status.self:grand_impact_ready present"], WEB)
    put(aoe, "enchanted_moulinet", ["status.self:magicked_swordplay present", NDC], WEB)
    put(aoe, "enchanted_moulinet", MELEE_OK + [NDC, NAC], WEB)
    for k in ("impact", "scatter"):
        put(aoe, k, [DC], WEB); put(aoe, k, [AC], WEB)
    put(aoe, "verthunder_ii", [NDC, BLK_LOW], WEB); put(aoe, "veraero_ii", [NDC, WHT_LOW], WEB)
    for j in ("jolt_iii", "jolt_ii", "jolt"): put(aoe, j, [])

    # ---- oGCD (weave): ready-status finishers first, then buffs, then cooldown damage
    put(og, "vice_of_thorns", ["status.self:vice_of_thorns_ready present"], WEB)
    put(og, "prefulgence", ["status.self:prefulgence_ready present"], WEB)
    put(og, "embolden", [], WEB)
    for side in (W, B):
        put(og, "manafication", ["combat.in_melee_range", "status.self:magicked_swordplay absent", NDC, "status.self:rdm_chain_er absent",
                                 "status.self:rdm_chain_ez absent", "status.self:rdm_chain_m1 absent", "status.self:rdm_chain_m2 absent",
                                 f"gauge:{S}<1", f"gauge:{side}<50"] + (["status.self:embolden present"] if lo >= 60 and alevel(BYKEY["embolden"]) <= lo else []), WEB)
    put(og, "acceleration", [NDC, NAC, f"gauge:{S}<3"], WEB)
    put(og, "contre_sixte", [], WEB)
    put(og, "fleche", [], WEB)
    put(og, "engagement", [], WEB)
    put(og, "corps_a_corps", [], WEB)
    put(og, "lucid_dreaming", ["mp.pct<=70"], "project-data")
    put(og, "magick_barrier", ["incoming.raidwide"], "project-data")
    return st, aoe, og

OPENER = ("web-informed (data/jobs/rotations/rdm.json S6 Game8 Lv90 page): Verthunder III, Veraero III, Swiftcast, Acceleration, Manafication, Embolden, then the three-hit "
          "enchanted melee combo; the engine cannot hold a GCD for a fixed sequence, so only the order priorities above are modelled and the first GCD is whatever the lists give (OPEN).")
brackets = []
for lo, hi in BR:
    st, aoe, og = lists(lo, hi)
    brackets.append({"fromLevel": lo, "toLevel": hi, "source": "e28-kits/RDM build_rdm_kit.py (sheet ownership at Lv%d-%d; order web-informed S4/S5/S6 via data/jobs/rotations/rdm.json)" % (lo, hi),
                     "fidelity": "kit complete from the local sheet; order web-informed; opener not modelled",
                     "fidelityGaps": ["opener sequence", "Scatter/Impact +50 potency under Acceleration", "gauge imbalance rule (not in any local sheet)", "Displacement backstep"],
                     "aoeMinTargets": 3, "st": st, "solo": None, "ogcd": og, "soloOgcd": None, "aoe": aoe,
                     "oracle": {"opener": OPENER, "firstMobCasts": None, "perMobSeconds": None}})
# ownership by level
own = []
act_rows = sorted((a for a in A), key=lambda a: (alevel(a), a["aid"]))
for lvl in range(50, 101):
    own.append({"level": lvl,
                "actions": [{"id": a["aid"], "name": aname(a), "ability": abil_id(a["key"]), "questLock": lock_of(a["key"]),
                             "replacedBy": next((abil_id(b["key"]) for b in A if abil_id(a["key"]) in b["replaces"] and alevel(b) <= lvl), None)} for a in act_rows if alevel(a) <= lvl],
                "traits": [t["traitId"] for t in kit_traits if t["level"] <= lvl],
                "gauges": {"whiteMana": 100, "blackMana": 100, "manaStacks": 3 if lvl >= 68 else 0}})
spec = {"schemaVersion": 1, "job": "RDM", "rule": "e22-spec-rotation-v1",
        "note": "E28 kit-RDM: generated by data/jobs/e28-kits/RDM/build_rdm_kit.py; do not edit by hand. RDM is unlocked at Lv50, so brackets start there.", "brackets": brackets}

def dump(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f: json.dump(obj, f, ensure_ascii=False, indent=1); f.write("\n")
dump(os.path.join(OUT, "rdm-catalog.json"), catalog)
dump(os.path.join(OUT, "curated", "rdm.json"), curated)
dump(os.path.join(OUT, "curated", "rdm.kit.json"), kit)
dump(os.path.join(OUT, "strategies", "rdm.json"), strategy)
dump(os.path.join(OUT, "spec-rotations", "rdm.json"), spec)
dump(os.path.join(OUT, "ownership-by-level.json"), {"schemaVersion": 1, "job": "RDM", "note": "Owned by sheet level; questLock != 0 means the action is quest-taught (Action.UnlockLink). replacedBy: an evolution that replaces it at that level.", "levels": own})
dump(os.path.join(OUT, "sheet-supplement.json"), {"schemaVersion": 1, "job": "RDM", "actions": [SUPPLEMENT],
     "note": "Rows of the local TC Action sheet that data/jobs/generated/rdm lacks (tools/job_audit keeps only rows with ClassJob = the job). The integrator should fold them into generated/rdm when that export is next regenerated."})
print("wrote", OUT, "abilities", len(A), "bindings", len(BIND))
