# kit-MNK hooks (integrator)

Prerequisite: rotation-PGL FINAL 02 applied first (work/e27/lanes/rotation-PGL). Hook H4 anchors on its Casting.cs line, and the kit reuses its ids
(pgl.steel_peak, pgl.steeled_meditation), keys (gaugePotencyBonus, gaugeGainInStatus, outOfCombatGaugeGain) and fury gauges.

Order: `git apply work/e27/lanes/kit-MNK/kit-mnk.patch` (NEW files only), then the six one-line hooks below. All of them are inert until
`OF_E28_KITS` names MNK (comma list, e.g. `OF_E28_KITS=MNK`): with the switch unset E28KitMnk.Apply returns at once and every E28Monk* method
returns "no effect" because the kit has no `e28Monk` block. `apply_hooks.py <root> [--check]` applies them exactly (CRLF aware, idempotent,
refuses unless each anchor occurs once).

| # | file | anchor (exact, occurs once at aea32d93 + 02) | action | line |
|---|------|--------------------------------------------|--------|------|
| H1 | src/Reimagined.Runs/JobData.cs (LoadManifest) | `        Apply(catalog, jobsDirectory);` | insert after | `        E28KitMnk.Apply(catalog, jobsDirectory);   // E27 kit-MNK hook (E28KitMnk.cs): OF_E28_KITS job overlays from data/jobs/e28-kits` |
| H2 | src/Reimagined.Combat/Kit.cs (GaugeRestriction) | `        if (GapCloserRestriction(actor, ability) is { } gap) return gap;` | insert before | `        if (E28MonkRestriction(actor, ability) is { } e28Monk) return e28Monk;   // E27 kit-MNK hook (E28MonkGauges.cs)` |
| H3 | src/Reimagined.Combat/Kit.cs (ResourceRestriction requiresStatus) | `        if (required.Length > 0 && ActiveStatus(actor, required) is null) return "requires-" + required;` | replace with | `        if (required.Length > 0 && ActiveStatus(actor, required) is null && !E28MonkFormFree(actor, ability)) return "requires-" + required;   // E27 kit-MNK hook: 震腳 / 無相身形 form bypass` |
| H4 | src/Reimagined.Combat/Casting.cs | `        potency += GaugePotencyBonus(actor, ability);   // E27 rotation-PGL hook (PugilistGauges.cs): 功力 bonus, spends one point` (from 02) | insert after | `        potency = E28MonkPotency(actor, ability, enemy, potency);   // E27 kit-MNK hook (E28MonkGauges.cs)` |
| H5 | src/Reimagined.Combat/ActorStatusEffects.cs (AfterAttackResolved) | `        ApplyGapCloser(actor, ability, enemy);` | insert before | `        E28MonkAfterAttack(actor, ability);   // E27 kit-MNK hook (E28MonkGauges.cs)` |
| H6 | src/Reimagined.Combat/Kit.cs (FinishUtility) | `        var instance = actor.Id + ":utility:" + ++actor.CastCounter;` | insert after | `        E28MonkAfterUtility(actor, ability);   // E27 kit-MNK hook (E28MonkGauges.cs)` |

Not needed: no catalog-manifest.json edit (the overlay is read from data/jobs/e28-kits/MNK by H1), no GameplayKeys row (the overlay only
uses keys that exist after 02; the MNK-only rules live in the kit's `e28Monk` block, read by E28MonkGauges.cs), no front change.

Optional (integrator's choice, not required by the checks): add `tests/Reimagined.E28KitMnk.Checks` to the suite runner. Run:
`dotnet build tests/Reimagined.E28KitMnk.Checks -m:1` then `Reimagined.E28KitMnk.Checks <repo root> [seconds]` (exit 0 = all PASS; about 10 min).

Coexistence: H1/H2/H6 only insert lines, so they stack with other lanes' insertions at the same anchors (kit-SCH/WAR/WHM after H1's anchor;
kit-* GaugeRestriction/FinishUtility lines). H3 is the only replacement; no other lane in work/e27/lanes replaces that line (grep at 2026-12-13).
kit-DRG's E28Kits.cs (RULES_E28_KITS, files catalog.json / mnk.kit.json / mnk.spec.json) is a different loader; this lane's file names do not
match its patterns, so both can land. If the integrator later merges the two loaders, move abilities.json/kit.json/spec-rotation.json into
whichever layout wins and delete E28KitMnk.cs and H1 together.
