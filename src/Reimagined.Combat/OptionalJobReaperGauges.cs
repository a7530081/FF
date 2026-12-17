// Adapted from work/e27/lanes/kit-RPR/rpr-kit.patch, ReaperGauges.cs.
// Only the isolated job catalogue enters these handlers. See the optional-jobs audit for source limits.
using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.Combat;

public sealed partial class CombatWorld
{
    private static IEnumerable<JsonElement> ReaperList(AbilityDefinition ability, string key)
    {
        if (ability.Gameplay.ValueKind != JsonValueKind.Object || !ability.Gameplay.TryGetProperty(key, out var value)) yield break;
        if (value.ValueKind == JsonValueKind.Array) foreach (var item in value.EnumerateArray()) yield return item;
        else if (value.ValueKind == JsonValueKind.Object) yield return value;
    }

    /// <summary>Potency added by statusPotencyBonus and gaugePotencyScale; spends what the rule says to spend.</summary>
    private double ReaperPotencyBonus(ActorState actor, AbilityDefinition ability)
    {
        var bonus = 0.0;
        foreach (var rule in ReaperList(ability, "statusPotencyBonus"))
        {
            var status = ActiveStatus(actor, PropText(rule, "status"));
            if (status is null) continue;
            bonus += Prop(rule, "bonus");
            if (rule.TryGetProperty("consume", out var consume) && consume.ValueKind == JsonValueKind.True) actor.Statuses.Remove(status.Id);
        }
        foreach (var rule in ReaperList(ability, "gaugePotencyScale"))
        {
            var gauge = PropText(rule, "gauge");
            var points = actor.Gauge(gauge);
            var from = (int)Prop(rule, "from", 1);
            if (points < from) continue;
            bonus += Prop(rule, "perPoint") * (points - from);
            if (rule.TryGetProperty("consumeAll", out var all) && all.ValueKind == JsonValueKind.True) actor.SetGauge(gauge, 0);
        }
        return bonus;
    }

    /// <summary>The damage multiplier that only the attacker who applied the status gets (every attacker would get EnemyTakenMultiplier).</summary>
    private double OwnTargetMultiplier(ActorState actor, EnemyState target)
    {
        var result = 1.0;
        foreach (var s in target.Statuses.Values)
            if (s.ExpiresAt > Tick && s.SourceId == actor.Id) result *= Prop(s.Definition, "ownerDamageTakenMultiplier", 1);
        return result;
    }

    /// <summary>applyStatus level window: a definition without fromLevel/toLevel always applies.</summary>
    private static bool StatusLevelWindow(ActorState actor, JsonElement definition) =>
        actor.PermanentLevel >= Prop(definition, "fromLevel", 1) && actor.PermanentLevel <= Prop(definition, "toLevel", 999);

    /// <summary>A target status that extends instead of restarting: remaining + seconds, capped at maxSeconds from now.</summary>
    private long ExtendTargetUntil(ActorState actor, EnemyState enemy, string id, JsonElement definition, long until)
    {
        if (!(definition.TryGetProperty("extendExisting", out var flag) && flag.ValueKind == JsonValueKind.True)) return until;
        if (!enemy.Statuses.TryGetValue(actor.Id + "|" + id, out var existing) || existing.ExpiresAt <= Tick) return until;
        return Math.Min(Tick + Seconds(Prop(definition, "maxSeconds", Prop(definition, "seconds"))), existing.ExpiresAt + Seconds(Prop(definition, "seconds")));
    }

    /// <summary>Status swaps and removals of an action; called at the end of GaugeTransactions (attack, heal and utility paths).</summary>
    private void ReaperTransactions(ActorState actor, AbilityDefinition ability)
    {
        foreach (var rule in ReaperList(ability, "transitionStatus"))
        {
            if (ActiveStatus(actor, PropText(rule, "requires")) is not { } held) continue;
            if (rule.TryGetProperty("consume", out var consume) && consume.ValueKind == JsonValueKind.True) actor.Statuses.Remove(held.Id);
            if (!rule.TryGetProperty("apply", out var apply) || !StatusLevelWindow(actor, apply)) continue;
            var id = PropText(apply, "id");
            if (id.Length == 0) continue;
            actor.Statuses[id] = new KitStatus { Id = id, SourceId = actor.Id, AbilityId = ability.Id, Definition = apply, StartedAt = Tick,
                ExpiresAt = Tick + Seconds(Prop(apply, "seconds", 30)), Stacks = (int)Prop(apply, "stacks", 1) };
        }
        // fillGauges {gauge: n}: set a gauge to n when the ability resolves. Not "gaugeGain": the planner's generic gauge generator
        // (RoleRotation.PlanGaugeGenerator) treats any off-GCD non-attack with gaugeGain as a free generator and ignores gaugeCost.
        if (ability.Gameplay.ValueKind == JsonValueKind.Object && ability.Gameplay.TryGetProperty("fillGauges", out var fills) && fills.ValueKind == JsonValueKind.Object)
            foreach (var f in fills.EnumerateObject()) ReaperGain(actor, f.Name, (int)f.Value.GetDouble() - actor.Gauge(f.Name), ability, "fill");
        if (ability.Gameplay.ValueKind == JsonValueKind.Object && ability.Gameplay.TryGetProperty("removesStatuses", out var names) && names.ValueKind == JsonValueKind.Array)
            foreach (var name in names.EnumerateArray())
                if (name.ValueKind == JsonValueKind.String && ActiveStatus(actor, name.GetString()!) is { } gone) actor.Statuses.Remove(gone.Id);
    }

    /// <summary>After a damaging hit: gauge gains tied to statuses (gaugeOnDefeat on a defeated target, grantsSourceGauge on the attacker).</summary>
    private void ReaperAfterHit(ActorState actor, AbilityDefinition ability, IEnumerable<EnemyState> targets, string instance)
    {
        if (OptionalActor(actor, "RPR"))
        foreach (var target in targets.Where(t => t.Health <= 0))
            foreach (var s in target.Statuses.Values.Where(s => s.SourceId == actor.Id && s.ExpiresAt > Tick).ToArray())
                if (s.Definition.TryGetProperty("gaugeOnDefeat", out var gains) && gains.ValueKind == JsonValueKind.Object)
                    foreach (var p in gains.EnumerateObject()) ReaperGain(actor, p.Name, (int)p.Value.GetDouble(), ability, instance);
        // 戰技或魔法 only: an oGCD hit does not feed the circle
        if (Gameplay.Flag(ability, "ogcd") || !Gameplay.IsAttack(ability)) return;
        foreach (var s in actor.Statuses.Values.Where(s => s.ExpiresAt > Tick && s.Stacks > 0).ToArray())
            if (s.Definition.TryGetProperty("grantsSourceGauge", out var gains) && gains.ValueKind == JsonValueKind.Object && actors.TryGetValue(s.SourceId, out var source) && source.Health > 0 && OptionalActor(source, "RPR"))
                foreach (var p in gains.EnumerateObject()) ReaperGain(source, p.Name, (int)p.Value.GetDouble(), ability, instance);
    }

    private void ReaperGain(ActorState owner, string gauge, int amount, AbilityDefinition cause, string instance)
    {
        var before = owner.Gauge(gauge);
        AddGauge(owner, gauge, amount);
        if (owner.Gauge(gauge) > before) Emit("resource-gained", owner.Id, null, cause.Id, owner.Gauge(gauge) - before, SourceAction(cause), instance, gauge);
    }

    /// <summary>boundGauges upkeep, called from UpdateKit every tick (an actor without such an owned ability costs nothing).</summary>
    private AbilityDefinition[]? reaperGaugeRules;

    private void ExpireBoundGauges(ActorState actor)
    {
        // Iterate the supplied binding rows, not every owned skill plus a full catalogue lookup on every tick.
        reaperGaugeRules ??= catalog.Abilities.Where(a => a.JobIds.Contains("RPR") &&
            a.Gameplay.ValueKind == JsonValueKind.Object && a.Gameplay.TryGetProperty("boundGauges", out _)).ToArray();
        foreach (var ability in reaperGaugeRules)
        {
            if (!actor.Abilities.ContainsKey(ability.Id) || ability.MinPermanentLevel > actor.PermanentLevel) continue;
            foreach (var rule in ReaperList(ability, "boundGauges"))
            {
                var status = ActiveStatus(actor, PropText(rule, "status"));
                var empty = PropText(rule, "endWhenEmpty");
                if (status is not null && empty.Length > 0 && actor.Gauge(empty) <= 0) { actor.Statuses.Remove(status.Id); status = null; }
                if (status is not null || !rule.TryGetProperty("gauges", out var gauges) || gauges.ValueKind != JsonValueKind.Array) continue;
                foreach (var gauge in gauges.EnumerateArray())
                    if (gauge.ValueKind == JsonValueKind.String && actor.Gauge(gauge.GetString()!) > 0) actor.SetGauge(gauge.GetString()!, 0);
            }
        }
    }
}
