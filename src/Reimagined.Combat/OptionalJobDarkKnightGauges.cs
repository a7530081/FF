// Adapted from work/e27/lanes/kit-DRK/01-kit-drk.patch, DarkKnightGauges.cs.
// Only the isolated job catalogue enters these handlers. See the optional-jobs audit for source limits.
using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.Combat;

public sealed partial class CombatWorld
{
    private static bool HasDrkKey(AbilityDefinition ability) =>
        ability.Gameplay.ValueKind == JsonValueKind.Object &&
        (ability.Gameplay.TryGetProperty("gaugeCostWaivedByStatus", out _) || ability.Gameplay.TryGetProperty("statusStackCost", out _));

    /// <summary>
    /// GaugeRestriction replacement for abilities that carry a DRK key. Returns true when it decided (<paramref name="result"/> is the
    /// restriction or null); false = the ability has none of these keys and the generic body runs.
    /// </summary>
    private bool DarkKnightRestriction(ActorState actor, AbilityDefinition ability, out string? result)
    {
        result = null;
        if (!HasDrkKey(ability)) return false;
        if (GapCloserRestriction(actor, ability) is { } gap) { result = gap; return true; }
        var waiver = Gameplay.Text(ability, "gaugeCostWaivedByStatus");
        var waived = waiver.Length > 0 && ActiveStatus(actor, waiver) is not null;
        if (!waived)
            foreach (var (id, amount) in GaugeMap(ability, "gaugeCost"))
                if (actor.Gauge(id) < amount) { result = "insufficient-" + id; return true; }
        foreach (var (id, amount) in GaugeMap(ability, "requiresGauge"))
            if (actor.Gauge(id) < amount) { result = "insufficient-" + id; return true; }
        var stack = Gameplay.Text(ability, "statusStackCost");
        if (stack.Length > 0 && ActiveStatus(actor, stack) is null) { result = "requires-" + stack; return true; }
        var required = Gameplay.Text(ability, "requiresStatus");
        if (required.Length > 0 && ActiveStatus(actor, required) is null) { result = "requires-" + required; return true; }
        if (Gameplay.Flag(ability, "requiresCombat") && !enemies.Values.Any(e => e.Attackable && e.Enmity.Count > 0)) { result = "requires-combat"; return true; }
        return true;
    }

    private void SpendStack(ActorState actor, string statusId)
    {
        if (ActiveStatus(actor, statusId) is not { } status) return;
        if (--status.Stacks <= 0) actor.Statuses.Remove(status.Id);
    }

    /// <summary>
    /// GaugeTransactions prefix. Always applies the per-hit gains of an active hit status (嗜血/血亂); returns true only when the ability
    /// carries a DRK key and this method did the whole transaction (cost or waiver, gains, consumesStatus).
    /// </summary>
    private bool DarkKnightTransactions(ActorState actor, AbilityDefinition ability, bool combo)
    {
        DarkKnightHitGains(actor, ability);
        if (!HasDrkKey(ability)) return false;
        var waiver = Gameplay.Text(ability, "gaugeCostWaivedByStatus");
        if (waiver.Length > 0 && ActiveStatus(actor, waiver) is not null) SpendStack(actor, waiver);
        else foreach (var (id, amount) in GaugeMap(ability, "gaugeCost")) actor.SetGauge(id, Math.Max(0, actor.Gauge(id) - amount));
        var stack = Gameplay.Text(ability, "statusStackCost");
        if (stack.Length > 0) SpendStack(actor, stack);
        foreach (var (id, amount) in GaugeMap(ability, "gaugeGain")) AddGauge(actor, id, amount);
        if (combo && actor.PermanentLevel >= Gameplay.Number(ability, "comboGaugeGainFromLevel"))
            foreach (var (id, amount) in GaugeMap(ability, "comboGaugeGain")) AddGauge(actor, id, amount);
        var consumed = Gameplay.Text(ability, "consumesStatus");
        if (consumed.Length > 0 && ActiveStatus(actor, consumed) is { } status) actor.Statuses.Remove(status.Id);
        return true;
    }

    /// <summary>A damaging GCD action (weaponskill or spell on the global recast) lands under 嗜血 / 血亂: MP and gauge per hit, one stack per hit.</summary>
    private void DarkKnightHitGains(ActorState actor, AbilityDefinition ability)
    {
        if (actor.Statuses.Count == 0 || !Gameplay.IsAttack(ability) || IsOffGlobal(ability)) return;
        foreach (var status in actor.Statuses.Values.ToArray())
        {
            if (status.ExpiresAt <= Tick || status.Stacks <= 0) continue;
            var definition = status.Definition;
            if (definition.ValueKind != JsonValueKind.Object) continue;
            var mana = (int)Prop(definition, "onHitManaGain");
            var gauge = definition.TryGetProperty("onHitGaugeGain", out var map) ? GaugeAmountsOf(map) : [];
            if (mana <= 0 && gauge.Count == 0) continue;
            if (mana > 0)
            {
                var before = actor.Mana;
                actor.Mana = Math.Min(actor.MaxMana, actor.Mana + mana);
                if (actor.Mana > before) Emit("resource-gained", actor.Id, null, ability.Id, actor.Mana - before, SourceAction(ability), null, "mana");
            }
            if (actor.PermanentLevel >= Prop(definition, "onHitGaugeGainFromLevel", 1))
                foreach (var (id, amount) in gauge) AddGauge(actor, id, amount);
            if (FlagOf(definition, "stacksPerHit") && --status.Stacks <= 0) actor.Statuses.Remove(status.Id);
        }
    }

    private static List<(string Id, int Amount)> GaugeAmountsOf(JsonElement map)
    {
        var list = new List<(string, int)>();
        if (map.ValueKind != JsonValueKind.Object) return list;
        foreach (var p in map.EnumerateObject()) if (p.Value.ValueKind == JsonValueKind.Number) list.Add((p.Name, (int)p.Value.GetDouble()));
        return list;
    }

    /// <summary>
    /// Per tick. A status applied by an ability with <c>shieldBreakStatus</c> whose shield is gone (Barrier 0) while the status has not expired
    /// was broken by damage: the caster gets the named status and the shield status ends. Barrier 0 at expiry is not a break (the engine
    /// resets Barrier at BarrierUntil, UpdateResources; the status ExpiresAt is the same tick as BarrierUntil).
    /// </summary>
    private void DarkKnightTick(ActorState actor)
    {
        if (actors.Count == 0) return;
        foreach (var holder in actors.Values)
            foreach (var status in holder.Statuses.Values.ToArray())
            {
                if (status.SourceId != actor.Id || status.ExpiresAt <= Tick || status.Stacks <= 0) continue;
                if (status.StartedAt >= Tick) continue;   // the tick after application: Barrier is set by ApplyStatuses in the same step
                if (Prop(status.Definition, "shieldFraction") <= 0 || holder.Barrier > 0 || holder.BarrierUntil <= Tick) continue;
                var ability = catalog.Ability(status.AbilityId);
                if (ability.Gameplay.ValueKind != JsonValueKind.Object || !ability.Gameplay.TryGetProperty("shieldBreakStatus", out var grant) ||
                    grant.ValueKind != JsonValueKind.Object) continue;
                holder.Statuses.Remove(status.Id);
                var id = PropText(grant, "id");
                if (id.Length == 0) continue;
                actor.Statuses[id] = new KitStatus { Id = id, SourceId = actor.Id, AbilityId = ability.Id, Definition = grant,
                    StartedAt = Tick, ExpiresAt = Tick + Seconds(Prop(grant, "seconds", 30)), Stacks = Math.Max(1, (int)Prop(grant, "stacks", 1)) };
                Emit("status-applied", actor.Id, actor.Id, ability.Id, (int)Prop(grant, "seconds", 30), SourceAction(ability), null, id);
            }
    }
}
