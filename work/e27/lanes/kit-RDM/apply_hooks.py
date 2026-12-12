"""Applies the kit-RDM hooks (HOOKS.md H1-H7) to a project root. Used on a scratch copy by the checker run; the integrator may run it on the main tree
(python -I -B -X utf8 apply_hooks.py <root>) or paste the lines of HOOKS.md by hand. Idempotent: a hook already present is left alone."""
import os, sys
root = os.path.abspath(sys.argv[1])
def edit(rel, before, after, new):
    """Insert the line `new` between the text `before` and the text `after` (which must follow it immediately). Exactly one place may match."""
    p = os.path.join(root, rel)
    s = open(p, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in s else "\n"
    if new.strip() in s: print("present", rel, new.strip()[:50]); return
    if "RdmStatusReachedLevel" in new and "StatusReachedLevel(actor, definition)) continue;" in s: print("present (kit-GNB H1 has the same gate; H4 not needed)", rel); return
    key = (before + "\n" + after).replace("\n", nl)
    if s.count(key) != 1: sys.exit(f"anchor in {rel} found {s.count(key)}x (want 1): {before[:70]}")
    s = s.replace(key, before.replace("\n", nl) + nl + new + nl + after.replace("\n", nl))
    open(p, "w", encoding="utf-8", newline="").write(s); print("hooked", rel, new.strip()[:60])

K = "src/Reimagined.Combat/Kit.cs"; C = "src/Reimagined.Combat/Casting.cs"
# H1 GameplayKeys.cs: the new rdm* keys (Parameter kind), after the row ending the Bard block (the last row of the dictionary)
edit("src/Reimagined.Runs/GameplayKeys.cs",
     '        ["damageReduction"] = Kind.Behaviour, ["mitigationDurationMultiplier"] = Kind.Behaviour,', "    };",
     '        ["rdmEnchanted"] = Kind.Parameter, ["rdmAcceleratable"] = Kind.Parameter, ["rdmGrantsDualcast"] = Kind.Parameter, ["rdmReplacedByFinisher"] = Kind.Parameter, ["rdmFinisherProc"] = Kind.Parameter, ["rdmBreaksCombo"] = Kind.Parameter,   // E28 kit-RDM hook')
# H2 Kit.cs GaugeRestriction: first statement
edit(K, "    private string? GaugeRestriction(ActorState actor, AbilityDefinition ability)\n    {", "        if (GapCloserRestriction(actor, ability) is { } gap) return gap;",
     "        if (RdmRestriction(actor, ability) is { } rdm) return rdm;   // E28 kit-RDM hook")
# H3 Kit.cs GaugeTransactions: first statement
edit(K, "    private void GaugeTransactions(ActorState actor, AbilityDefinition ability, bool combo)\n    {", "        foreach (var (id, amount) in GaugeMap(ability, \"gaugeCost\")) actor.SetGauge(id, Math.Max(0, actor.Gauge(id) - amount));",
     "        RdmBeforeGauge(actor, ability);   // E28 kit-RDM hook")
# H4 Kit.cs ApplyStatuses: level gate of a status definition (same meaning as kit-GNB H1; integrate only one of them)
edit(K, "            if (id.Length == 0) continue;", "            if (enemyScope is { } scope && scope != (PropText(definition, \"target\", \"self\") == \"target\")) continue;",
     "            if (!RdmStatusReachedLevel(actor, definition)) continue;   // E28 kit-RDM hook")
# H5 Kit.cs FinishUtility, after ExtendStatuses
edit(K, "        ExtendStatuses(actor, ability);", "        if (MaxCharges(actor, ability) > 1 || Gameplay.Text(ability, \"cooldownGroup\").Length > 0) SpendCharge(actor, ability);",
     "        RdmAfterUtility(actor, ability);   // E28 kit-RDM hook")
# H6 Casting.cs BeginAbility: 促進 makes the spell instant
edit(C, "        var naturallyInstant = NaturallyInstant(actor, ability);", "        if (!naturallyInstant && actor.InstantCharges == 0) prepareHardcast?.Invoke();",
     "        naturallyInstant |= RdmAcceleratedCast(actor, ability);   // E28 kit-RDM hook")
# H7 Casting.cs ResolveCast attack path, after RollProc
edit(C, "        RollProc(actor, ability, cast.Id);", "        if (enemy is not null && Gameplay.Element(ability) == \"thunder\")",
     "        RdmAfterCast(actor, ability, cast);   // E28 kit-RDM hook")
