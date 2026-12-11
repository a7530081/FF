"""Write pending/legacy-blocked-additions.json: the item B actions for MRD/WAR/CNJ/WHM that CANNOT be applied as plain data edits.

Those four jobs live in blackmage-v31/conjurer-starter/marauder-starter/job-promotions.json, which JobSim `golden` loads directly
(Golden.LegacyFiles). Measured 2026-12-06: adding even one unused ability (war.upheaval) to job-promotions.json changes the first line
of the 736-scenario golden (the '# supported' id list), so the byte-identity requirement blocks every such edit. Values below are read
from data/jobs/generated; nothing is applied until the golden policy is decided. Run: py work/engine_jobs/pending/make_legacy_blocked.py
"""
import json, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
GEN = os.path.join(ROOT, "data", "jobs", "generated")

def rec(job, action):
    return {a["id"]: a for a in json.load(open(os.path.join(GEN, job, "actions.json"), encoding="utf-8"))["actions"]}[action]

def base(job, action, id, jobs, cat, tags, gp):
    r = rec(job, action); s = r["sheet"]
    return {"id": id, "name": r["name"], "sourceActionIds": [action], "sourceUnlockLevel": s["unlockLevel"], "iconId": s["icon"]["id"],
            "minPermanentLevel": s["unlockLevel"], "category": cat, "jobIds": jobs, "tags": tags, "gameplay": dict({"castSeconds": s["castSeconds"]}, **gp)}

def v(job, action, key):
    r = rec(job, action)
    b = [b for b in r["parsed"]["levelBrackets"] if b["fromLevel"] <= r["sheet"]["unlockLevel"] <= b["toLevel"]][0]
    x = b["values"][key]; return x["value"] if isinstance(x, dict) else x

cd = lambda job, a: rec(job, a)["sheet"]["recastSeconds"]
out = {
 "note": "Ready-to-apply additions blocked by the legacy golden. 'expressible' entries use existing effect types; 'needs-engine' entries are listed with the missing effect.",
 "blockedBy": "JobSim golden byte-identity (Golden.LegacyFiles loads marauder-starter.json, conjurer-starter.json, job-promotions.json directly)",
 "expressible": [
  {"file": "job-promotions.json", "jobList": "WAR allowedSkillIds (+ job quest gating as the existing WAR abilities)",
   "ability": base("war", 3552, "war.equilibrium", ["WAR"], "tactical", ["survival", "heal"], {"ogcd": True, "healPotency": v("war", 3552, "healPotency"), "cooldownSeconds": cd("war", 3552)}),
   "wiring": "PlanRoleWeave self-heal rule already takes the first off-GCD heal below selfHealBelowFraction; no planner change. HoT part (Lv84+, 200 for 15 s) not modelled."},
  {"file": "job-promotions.json", "jobList": "WAR allowedSkillIds",
   "ability": base("war", 7387, "war.upheaval", ["WAR"], "active", ["physical", "melee"], {"ogcd": True, "element": "physical", "potency": v("war", 7387, "potency"), "rangeMeters": 3, "cooldownSeconds": cd("war", 7387)}),
   "wiring": "PlanBurstWeave 'ogcd.damage' fires it (instant, gauge-free). Shares its cooldown with Orogeny at Lv86+ (not modelled)."},
  {"file": "job-promotions.json", "jobList": "WAR allowedSkillIds",
   "ability": base("war", 3551, "war.raw_intuition", ["WAR"], "tactical", ["tank", "defense"], {"ogcd": True, "cooldownSeconds": cd("war", 3551),
        "applyStatus": {"id": "raw_intuition", "name": "原初的直覺", "target": "self", "seconds": 6, "damageTakenMultiplier": 0.9}}),
   "wiring": "NEEDS a planner tag: PlanTankDuties puts every mitigation without gaugeCost in 'longs'; a 25 s recast must be a 'short'. Heal 400 on weaponskill hit is not modelled (needs an on-hit heal effect)."},
  {"file": "conjurer-starter.json/job-promotions.json", "jobList": "WHM allowedSkillIds",
   "ability": base("whm", 3570, "whm.tetragrammaton", ["WHM"], "tactical", ["heal", "single"], {"ogcd": True, "healPotency": v("whm", 3570, "healPotency"), "rangeMeters": 30, "cooldownSeconds": cd("whm", 3570)}),
   "wiring": "PlanHealerWeave step 2 (oGCD single heal at predicted <= ogcdHealFraction 0.5). Charges at Lv98 not modelled."},
  {"file": "job-promotions.json", "jobList": "WHM allowedSkillIds",
   "ability": base("whm", 3569, "whm.asylum", ["WHM"], "tactical", ["heal", "area", "hot"], {"ogcd": True, "rangeMeters": 30, "cooldownSeconds": cd("whm", 3569),
        "applyStatus": {"id": "asylum", "name": "庇護所", "target": "party", "radiusMeters": 15, "seconds": 24, "hotPotency": 100}}),
   "wiring": "NEEDS a healer-weave rule for an area oGCD heal-over-time (none exists); the ground zone is approximated as a party status (adaptation)."},
  {"file": "job-promotions.json", "jobList": "WHM allowedSkillIds",
   "ability": base("whm", 16536, "whm.temperance", ["WHM"], "tactical", ["heal", "defense"], {"ogcd": True, "cooldownSeconds": cd("whm", 16536),
        "applyStatus": {"id": "temperance", "name": "節制", "target": "party", "radiusMeters": 50, "seconds": 20, "damageTakenMultiplier": 0.9}}),
   "wiring": "NEEDS a healer-weave rule for party mitigation; the +20% healing part needs a heal-multiplier status effect (not expressible today)."},
  {"file": "job-promotions.json", "jobList": "WHM allowedSkillIds",
   "ability": base("whm", 3571, "whm.assize", ["WHM"], "tactical", ["heal", "attack"], {"ogcd": True, "element": "unaspected", "potency": v("whm", 3571, "potency"), "healPotency": 400,
        "areaCenteredOnCaster": True, "radiusMeters": 20, "healArea": True, "cooldownSeconds": cd("whm", 3571)}),
   "wiring": "NEEDS a rule: the healer weave never fires off-GCD attacks, and an ability that both attacks and heals has no planner slot. MP +5% not modelled."},
 ],
 "needsEngineEffect": [
  {"action": "war 43 死鬥 (Holmgang)", "missing": "survive-at-1-HP status (damage cannot reduce HP below 1) plus target bind; damageTakenMultiplier 0 would be a true invulnerability, not this."},
  {"action": "war 40 戰慄 (Thrill of Battle)", "missing": "max-HP +20% status with an instant heal of 20% max HP (no max-HP modifier exists)."},
  {"action": "war 7386 猛攻 (Onslaught)", "missing": "charge-based gap closer: the weave rule would fire it at 20 m forever and move the actor; needs a movement-aware tag."},
  {"action": "pld 22 壁壘 (Bulwark)", "missing": "'always block' status (block chance 100%); the engine has no block mechanic. Lives in gladiator-starter.json (not legacy) but is not added because nothing can express it."},
  {"action": "whm 7430 無中生有 (Thin Air)", "missing": "'next action costs 0 MP' consumable status with 2 charges (manaCostMultiplier is a passive, not a consumed buff)."},
 ],
}
json.dump(out, open(os.path.join(os.path.dirname(__file__), "legacy-blocked-additions.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("wrote", len(out["expressible"]), "expressible,", len(out["needsEngineEffect"]), "need engine effects")
