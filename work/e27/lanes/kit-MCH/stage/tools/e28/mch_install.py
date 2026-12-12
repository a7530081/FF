"""kit-MCH integrator script (idempotent). Installs the MCH kit into a repo tree and applies the engine hooks of work/e27/lanes/kit-MCH/HOOKS.md.

Usage: mch_install.py <repo-root> [--data] [--hooks]      (default: both)
  --data   copies data/jobs/e28-kits/MCH/* to the four fixed loader paths and adds the catalog file to data/jobs/catalog-manifest.json
  --hooks  applies the engine hooks (Casting.cs x2, Kit.cs x5, GameplayKeys.cs x1); each hook is a one-line edit marked 'E28 kit-MCH hook'
Exits non-zero when an anchor line is missing (the tree changed under the hooks): nothing is written in that case."""
import json, shutil, sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
do_data = "--data" in sys.argv or "--hooks" not in sys.argv
do_hooks = "--hooks" in sys.argv or "--data" not in sys.argv
MARK = "E28 kit-MCH hook"

HOOKS = {
    "src/Reimagined.Combat/Casting.cs": [
        ("        potency += Gameplay.Number(ability, \"potencyPerRank\") * (actor.Abilities.GetValueOrDefault(ability.Id, 1) - 1);\n",
         "        potency += MachinistPotencyBonus(actor, ability);   // " + MARK + " (MachinistGauges.cs): 過熱 flat potency, pet strike scaling\n"
         "        potency += Gameplay.Number(ability, \"potencyPerRank\") * (actor.Abilities.GetValueOrDefault(ability.Id, 1) - 1);\n"),
        ("        if (GaugeRestriction(actor, ability) is { } missing) return new(false, missing);\n        if (UseDuty(actor, ability, targetId) is { } duty) return duty;\n",
         "        if (GaugeRestriction(actor, ability) is { } missing) return new(false, missing);\n"
         "        if (MachinistUtility(actor, ability, targetId) is { } detonation) return detonation;   // " + MARK + ": 起爆\n"
         "        if (UseDuty(actor, ability, targetId) is { } duty) return duty;\n"),
    ],
    "src/Reimagined.Combat/Kit.cs": [
        ("        foreach (var effect in TraitEffects(actor, ability, \"gcdSeconds\")) seconds = effect.Value;\n",
         "        foreach (var effect in TraitEffects(actor, ability, \"gcdSeconds\")) seconds = effect.Value;\n"
         "        seconds = MachinistGcdSeconds(actor, ability, seconds);   // " + MARK + ": 1.5 s while 過熱\n"),
        ("        foreach (var (id, amount) in GaugeMap(ability, \"gaugeCost\"))\n            if (actor.Gauge(id) < amount) return \"insufficient-\" + id;\n",
         "        foreach (var (id, amount) in MachinistCostMap(actor, ability))   // " + MARK + ": free Hypercharge, whole-gauge summon\n            if (actor.Gauge(id) < amount) return \"insufficient-\" + id;\n"),
        ("        foreach (var (id, amount) in GaugeMap(ability, \"gaugeCost\")) actor.SetGauge(id, Math.Max(0, actor.Gauge(id) - amount));\n",
         "        MachinistUse(actor, ability, combo);   // " + MARK + "\n"
         "        foreach (var (id, amount) in MachinistCostMap(actor, ability)) actor.SetGauge(id, Math.Max(0, actor.Gauge(id) - amount));   // " + MARK + "\n"),
        ("        SyncMaxHealth(actor);\n        GenerateGauges(actor);\n",
         "        MachinistUpkeep(actor);   // " + MARK + ": Wildfire and summon expiry\n        SyncMaxHealth(actor);\n        GenerateGauges(actor);\n"),
    ],
    "src/Reimagined.Runs/GameplayKeys.cs": [
        ("        [\"damageReduction\"] = Kind.Behaviour, [\"mitigationDurationMultiplier\"] = Kind.Behaviour,\n",
         "        [\"damageReduction\"] = Kind.Behaviour, [\"mitigationDurationMultiplier\"] = Kind.Behaviour,\n"
         "        [\"consumesStatusStack\"] = Kind.Parameter, [\"overheatedGcdSeconds\"] = Kind.Parameter, [\"cooldownReduction\"] = Kind.Parameter, [\"freeWithStatus\"] = Kind.Parameter,   // " + MARK + " (MachinistGauges.cs)\n"
         "        [\"summonFromGauge\"] = Kind.Parameter, [\"endsSummon\"] = Kind.Parameter, [\"petPotencyScalesWithGauge\"] = Kind.Parameter, [\"startsWildfire\"] = Kind.Parameter,\n"
         "        [\"wildfirePotencyPerHit\"] = Kind.Parameter, [\"wildfireMaxHits\"] = Kind.Parameter, [\"detonates\"] = Kind.Behaviour, [\"levelStatus\"] = Kind.Parameter,\n"),
    ],
}

if do_hooks:
    plan = {}
    for rel, edits in HOOKS.items():
        text = (root / rel).read_text("utf-8")
        crlf = "\r\n" in text
        t = text.replace("\r\n", "\n")
        for old, new in edits:
            if new in t: continue                       # already applied
            if t.count(old) != 1:
                sys.exit("anchor not found exactly once in %s:\n%s" % (rel, old))
            t = t.replace(old, new)
        plan[rel] = t.replace("\n", "\r\n") if crlf else t
    for rel, t in plan.items():
        (root / rel).write_text(t, "utf-8", newline="")
    print("hooks applied:", ", ".join(plan))

if do_data:
    src = root / "data/jobs/e28-kits/MCH"
    jobs = root / "data/jobs"
    for name, dst in (("mch.curated.json", "curated/mch.json"), ("mch.kit.json", "curated/mch.kit.json"),
                      ("mch.strategy.json", "strategies/mch.json"), ("mch.spec-rotation.json", "spec-rotations/mch.json")):
        shutil.copyfile(src / name, jobs / dst)
    mp = jobs / "catalog-manifest.json"
    manifest = json.loads(mp.read_text("utf-8"))
    entry = "e28-kits/MCH/mch-catalog.json"
    if entry not in manifest["files"]:
        manifest["files"].append(entry)
        mp.write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")
    print("data installed")
