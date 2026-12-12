using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.Combat;

/// <summary>
/// E28 lane kit-PCT: the canvas, paint, palette and status rules the 繪靈法師 kit (data/jobs/e28-kits/PCT) needs and the generic engine did not have.
/// No ability id appears here: every rule is keyed by data (gameplay keys prefixed <c>pct</c> so no other kit lane collides), and an ability without
/// these keys is untouched (every method is a no-op then). Pattern of work/e27/lanes/kit-MCH (MachinistGauges.cs). Hooks: work/e27/lanes/kit-PCT/HOOKS.md.
/// <list type="bullet">
/// <item><c>pctForbidsStatus</c> [{status, fromLevel}]: refused while the status is active, from the level on which the hotbar replacement exists
/// (TC 火焰之紅 becomes 勁風之綠 in 乙太色調 once 勁風之綠 is learnt; 發動條件：非減色混合狀態中).</item>
/// <item><c>pctRequiresStatuses</c> [names]: every status must be active (巨岩之純黃: 乙太色調且減色混合狀態中).</item>
/// <item><c>pctRequiresGauge</c> {gauge: value}: the gauge must hold exactly that value (canvas contents, creature cycle, portrait).</item>
/// <item><c>pctRequiresStacks</c> {status, stacks, fromLevel}: exact stack count from a level (重錘敲章 3 / 重錘掠刷 2 / 重錘拋光 1 stacks of 重錘連擊
/// from Lv86, Trait 540; the stack-to-step mapping is INFERRED: the sheet states the combo order and 3 stacks only).</item>
/// <item><c>pctPaletteCost</c> {gauge, amount, freeWithStatus}: spends the gauge unless the status is active, which is consumed instead
/// (減色混合: 調色值50點, Action cost type 91 value 50; 星空構想 grants 減色混合預備「可以發動減色混合」).</item>
/// <item><c>pctSpendsStack</c> (status name): one stack per use (減色混合 3 stacks, 重錘連擊 3 stacks).</item>
/// <item><c>pctClearsStatuses</c> [names]: removed on use (a new 乙太色調 replaces 乙太色調II).</item>
/// <item><c>pctSetsGauge</c> {gauge: {level: value}}: sets a gauge to the value of the highest level reached (canvas painted / cleared, next creature).</item>
/// <item><c>pctLevelStatuses</c> [status definitions with fromLevel and optional requiresGauge]: self statuses granted on use from a level.</item>
/// <item><c>pctHyperphantasia</c>: while a self status with <c>castAndRecastMultiplier</c> (繪靈幻景, 5 stacks) and its <c>effectRequiresStatus</c>
/// (星空構想, standing for the 藝術空間) are active the cast and GCD are multiplied (25% shorter) and one stack is spent at resolve; the last stack grants
/// the status's <c>onDepletedStatus</c> from its level (彩虹點滴效果提高, Lv92, Trait 543).</item>
/// <item><c>pctInstantOutOfCombat</c> / <c>pctInstantWithStatus</c>: no cast time out of combat (motifs) or while a status is active (彩虹點滴).</item>
/// <item><c>pctCastUtility</c>: a cast spell without damage (motifs): takes the hard-cast path (cast bar, GCD) and resolves to its gauge effects only.</item>
/// <item><c>pctPartyHeal</c> {potency, radiusMeters}: heal on resolve for every living ally within the radius of the caster (天星棱光 恢復力：400).</item>
/// <item><c>pctDashMeters</c>: 速塗 moves the actor up to N metres along its movement input, else towards its target (no facing model; INFERRED).</item>
/// </list>
/// </summary>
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

    /// <summary>Hook: Casting.cs ResolveCast, before the role-cast branch. A cast utility (motif) resolves to its gauge and self-status effects.</summary>
    private bool PctResolveUtilityCast(ActorState actor, PendingCast cast)
    {
        if (!Gameplay.Flag(cast.Ability, "pctCastUtility")) return false;
        GaugeTransactions(actor, cast.Ability, false);
        ApplyStatuses(actor, cast.Ability, "applyStatus", null, null, cast.Id, enemyScope: false);
        Emit("cast-completed", actor.Id, actor.Id, cast.Ability.Id, cast.ManaCost, SourceAction(cast.Ability), cast.Id,
            castStartedAt: cast.StartedAt, resolvesAt: cast.CompletesAt);
        return true;
    }

    /// <summary>
    /// Hook: RoleRotation.cs PlanRole, before the outline damage loop (reached only when no E22 spec bracket planned the GCD, i.e. the
    /// SpecRotations rule is off). The generic loop only casts attacks, so a 繪靈法師 would never paint and its muses (oGCD attacks the burst
    /// weave already uses) would stay unusable: paint the first legal motif (landscape, weapon, creature) whose canvas is empty.
    /// </summary>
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
        if (IsBound(actor)) return new(false, "bound");
        double dx = actor.MoveInput.X, dz = actor.MoveInput.Z;
        if (dx == 0 && dz == 0 && (targetId ?? actor.TargetId) is { } t && enemies.TryGetValue(t, out var enemy))
        { dx = enemy.Position.X - actor.Position.X; dz = enemy.Position.Z - actor.Position.Z; }
        var length = Math.Sqrt(dx * dx + dz * dz);
        if (length > 1e-6)
            for (var step = meters; step > 0; step -= 0.5)
            {
                var to = new CombatPoint(actor.Position.X + dx / length * step, actor.Position.Z + dz / length * step, actor.Position.Y);
                if (!geometry.CanStand(to) || !geometry.HasLineOfSight(actor.Position, to)) continue;
                actor.Position = to;
                break;
            }
        FinishUtility(actor, ability, actor.Id);
        return new(true, "accepted");
    }
}
