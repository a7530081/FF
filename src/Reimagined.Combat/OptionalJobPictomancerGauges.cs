// Adapted from work/e27/lanes/kit-PCT/kit-PCT.patch, PictomancerGauges.cs.
// Only the isolated job catalogue enters these handlers. See the optional-jobs audit for source limits.
using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.Combat;

public sealed partial class CombatWorld
{
    private static bool PctHas(AbilityDefinition ability, string key) =>
        ability.Gameplay.ValueKind == JsonValueKind.Object && ability.Gameplay.TryGetProperty(key, out _);

    private static IEnumerable<JsonElement> PctArray(AbilityDefinition ability, string key)
    {
        if (ability.Gameplay.ValueKind != JsonValueKind.Object || !ability.Gameplay.TryGetProperty(key, out var v)) yield break;
        if (v.ValueKind == JsonValueKind.Array) foreach (var e in v.EnumerateArray()) yield return e;
        else yield return v;
    }

    /// <summary>The active hyperphantasia-style status that applies to this ability now, or null.</summary>
    private KitStatus? PctHyperStatus(ActorState actor, AbilityDefinition ability)
    {
        if (!Gameplay.Flag(ability, "pctHyperphantasia")) return null;
        foreach (var s in actor.Statuses.Values)
        {
            if (s.ExpiresAt <= Tick || s.Stacks <= 0 || Prop(s.Definition, "castAndRecastMultiplier") <= 0) continue;
            var zone = PropText(s.Definition, "effectRequiresStatus");
            if (zone.Length == 0 || ActiveStatus(actor, zone) is not null) return s;
        }
        return null;
    }

    /// <summary>Hook: head of Kit.cs GaugeRestriction (after the gap-closer check).</summary>
    private string? PctRestriction(ActorState actor, AbilityDefinition ability)
    {
        if (ability.Gameplay.ValueKind != JsonValueKind.Object) return null;
        foreach (var f in PctArray(ability, "pctForbidsStatus"))
            if (actor.PermanentLevel >= Prop(f, "fromLevel", 1) && ActiveStatus(actor, PropText(f, "status")) is not null) return "forbidden-while-" + PropText(f, "status");
        foreach (var name in PctArray(ability, "pctRequiresStatuses"))
            if (name.ValueKind == JsonValueKind.String && ActiveStatus(actor, name.GetString()!) is null) return "requires-" + name.GetString();
        if (ability.Gameplay.TryGetProperty("pctRequiresGauge", out var exact) && exact.ValueKind == JsonValueKind.Object)
            foreach (var p in exact.EnumerateObject())
                if (p.Value.ValueKind == JsonValueKind.Number && actor.Gauge(p.Name) != (int)p.Value.GetDouble()) return "requires-" + p.Name + "-" + (int)p.Value.GetDouble();
        if (ability.Gameplay.TryGetProperty("pctRequiresStacks", out var st) && st.ValueKind == JsonValueKind.Object &&
            actor.PermanentLevel >= Prop(st, "fromLevel", 1) && (ActiveStatus(actor, PropText(st, "status"))?.Stacks ?? 0) != (int)Prop(st, "stacks"))
            return "requires-" + PropText(st, "status") + "-" + (int)Prop(st, "stacks");
        if (ability.Gameplay.TryGetProperty("pctPaletteCost", out var cost) && cost.ValueKind == JsonValueKind.Object &&
            !(PropText(cost, "freeWithStatus") is { Length: > 0 } free && ActiveStatus(actor, free) is not null) &&
            actor.Gauge(PropText(cost, "gauge")) < (int)Prop(cost, "amount")) return "insufficient-" + PropText(cost, "gauge");
        return null;
    }

    /// <summary>Hook: Kit.cs GaugeTransactions, before the generic gains (casts and utilities both pass here).</summary>
    private void PctUse(ActorState actor, AbilityDefinition ability)
    {
        if (ability.Gameplay.ValueKind != JsonValueKind.Object) return;
        var g = ability.Gameplay;
        if (g.TryGetProperty("pctPaletteCost", out var cost) && cost.ValueKind == JsonValueKind.Object)
        {
            if (PropText(cost, "freeWithStatus") is { Length: > 0 } free && ActiveStatus(actor, free) is { } ready) actor.Statuses.Remove(ready.Id);
            else actor.SetGauge(PropText(cost, "gauge"), Math.Max(0, actor.Gauge(PropText(cost, "gauge")) - (int)Prop(cost, "amount")));
        }
        if (Gameplay.Text(ability, "pctSpendsStack") is { Length: > 0 } stackName && ActiveStatus(actor, stackName) is { } stack && --stack.Stacks <= 0)
            actor.Statuses.Remove(stack.Id);
        foreach (var name in PctArray(ability, "pctClearsStatuses"))
            if (name.ValueKind == JsonValueKind.String && ActiveStatus(actor, name.GetString()!) is { } cleared) actor.Statuses.Remove(cleared.Id);
        if (g.TryGetProperty("pctSetsGauge", out var sets) && sets.ValueKind == JsonValueKind.Object)
            foreach (var p in sets.EnumerateObject())
            {
                if (p.Value.ValueKind != JsonValueKind.Object) continue;
                double? value = null; var threshold = -1;
                foreach (var e in p.Value.EnumerateObject())
                    if (int.TryParse(e.Name, out var l) && l <= actor.PermanentLevel && l > threshold && e.Value.ValueKind == JsonValueKind.Number) { threshold = l; value = e.Value.GetDouble(); }
                if (value is { } v) actor.SetGauge(p.Name, Math.Clamp((int)v, 0, Math.Max(0, GaugeMaximum(actor, p.Name))));
            }
        foreach (var d in PctArray(ability, "pctLevelStatuses")) PctGrant(actor, ability, d);
        if (PctHyperStatus(actor, ability) is { } hyper && --hyper.Stacks <= 0)
        {
            actor.Statuses.Remove(hyper.Id);
            if (hyper.Definition.TryGetProperty("onDepletedStatus", out var next) && next.ValueKind == JsonValueKind.Object) PctGrant(actor, ability, next);
        }
        if (g.TryGetProperty("pctPartyHeal", out var heal) && heal.ValueKind == JsonValueKind.Object && Prop(heal, "potency") > 0)
        {
            var amount = (int)Math.Round(Prop(heal, "potency") * actor.WeaponMultiplier * TraitMultiplier(actor, ability, "healMultiplier"));
            foreach (var ally in actors.Values.Where(a => a.Health > 0 && a.Position.Distance(actor.Position) <= Prop(heal, "radiusMeters", 30))
                         .OrderBy(a => a.Id, StringComparer.Ordinal).ToArray())
            {
                var restored = RestoreHealth(actor, ally, amount);
                if (restored > 0) Emit("healed", actor.Id, ally.Id, ability.Id, restored, SourceAction(ability), actor.Id + ":pct-heal:" + actor.CastCounter, "attack-heal");
            }
        }
    }

    private void PctGrant(ActorState actor, AbilityDefinition ability, JsonElement d)
    {
        if (actor.PermanentLevel < Prop(d, "fromLevel", 1) || PropText(d, "id") is not { Length: > 0 } id) return;
        if (d.TryGetProperty("requiresGauge", out var need) && need.ValueKind == JsonValueKind.Object &&
            need.EnumerateObject().Any(p => p.Value.ValueKind == JsonValueKind.Number && actor.Gauge(p.Name) < (int)p.Value.GetDouble())) return;
        actor.Statuses[id] = new KitStatus { Id = id, SourceId = actor.Id, AbilityId = ability.Id, Definition = d, StartedAt = Tick,
            ExpiresAt = Tick + Seconds(Prop(d, "seconds", 30)), Stacks = (int)Prop(d, "stacks", 1) };
        Emit("status-applied", actor.Id, actor.Id, ability.Id, (int)Prop(d, "seconds", 30), SourceAction(ability), actor.Id + ":pct:" + actor.CastCounter, id);
    }

    /// <summary>Hook: Casting.cs BeginAbility, after NaturallyInstant. Instant out of combat (motifs) or while a status is active (彩虹點滴).</summary>
    private bool PctInstant(ActorState actor, AbilityDefinition ability) =>
        Gameplay.Flag(ability, "pctInstantOutOfCombat") && !InCombat() ||
        Gameplay.Text(ability, "pctInstantWithStatus") is { Length: > 0 } s && ActiveStatus(actor, s) is not null;

    /// <summary>Hook: Casting.cs CastDuration, before speed scaling.</summary>
    private double PctCastSeconds(ActorState actor, AbilityDefinition ability, double seconds) =>
        PctHyperStatus(actor, ability) is { } h ? seconds * Prop(h.Definition, "castAndRecastMultiplier", 1) : seconds;

    /// <summary>Hook: Kit.cs GcdTicks, after the trait GCD values.</summary>
    private double PctGcdSeconds(ActorState actor, AbilityDefinition ability, double seconds) =>
        PctHyperStatus(actor, ability) is { } h ? seconds * Prop(h.Definition, "castAndRecastMultiplier", 1) : seconds;

    /// <summary>RoleRotation fallback when the supplied spec did not choose a GCD. CastSelfUtility resolves the motif.</summary>
    private bool PctOutlineMotif(ActorState actor, IReadOnlyList<AbilityDefinition> owned)
    {
        foreach (var motif in owned.Where(a => Gameplay.Flag(a, "pctCastUtility"))
                     .OrderBy(a => a.Tags.Contains("landscape") ? 0 : a.Tags.Contains("weapon") ? 1 : 2).ThenBy(a => a.Id, StringComparer.Ordinal))
            if (GaugeRestriction(actor, motif) is null && RoleUse(actor, motif, actor.Id, "pct.motif")) return true;
        return false;
    }

    /// <summary>Hook: Casting.cs UseUtility, after the role effects. 速塗 (pctDashMeters).</summary>
    private CombatCommandResult? PctUtility(ActorState actor, AbilityDefinition ability, string? targetId)
    {
        var meters = Gameplay.Number(ability, "pctDashMeters");
        if (meters <= 0) return null;
        if (GaugeRestriction(actor, ability) is { } missing) return new(false, missing);
        var dash = OptionalDash(actor, ability, meters, targetId ?? actor.TargetId);
        if (dash.Accepted) FinishUtility(actor, ability, actor.Id);
        return dash;
    }
}
