// Adapted from work/e27/lanes/kit-MCH/kit-MCH.patch, MachinistGauges.cs.
// Only the isolated job catalogue enters these handlers. See the optional-jobs audit for source limits.
using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.Combat;

public sealed partial class CombatWorld
{
    private sealed record WildfireRun(string AbilityId, EnemyState Target, long ExpiresAt, int Hits, int MaxHits);
    private sealed record SummonRun(string StatusId, string StrikeAbilityId, int Spent, long ExpiresAt);

    // Character ids may be reused after leaving an encounter. Keep charge and hit state attached to the actor instance.
    private sealed class MachinistState
    {
        public WildfireRun? Wildfire;
        public SummonRun? Summon;
    }

    private static readonly System.Runtime.CompilerServices.ConditionalWeakTable<ActorState, MachinistState> Machinists = new();
    private static MachinistState Machinist(ActorState actor) => Machinists.GetValue(actor, static _ => new());

    /// <summary>Hook: Casting.cs after the base potency. Status flat bonus and pet strike scaling.</summary>
    private double MachinistPotencyBonus(ActorState actor, AbilityDefinition ability)
    {
        var bonus = 0.0;
        foreach (var s in actor.Statuses.Values)
        {
            if (s.ExpiresAt <= Tick || s.Stacks <= 0) continue;
            var amount = Prop(s.Definition, "potencyBonus");
            var tag = PropText(s.Definition, "potencyBonusTag");
            if (amount > 0 && tag.Length > 0 && ability.Tags.Contains(tag)) bonus += amount;
        }
        if (Gameplay.Flag(ability, "petPotencyScalesWithGauge") && Machinist(actor).Summon is { } run)
            bonus += Value(actor, ability, "potency") * StrikeScale(run.Spent);
        return bonus;
    }

    private static double StrikeScale(int spent) => Math.Clamp((spent - 50) / 50.0, 0, 1);

    /// <summary>Hook: Kit.cs GetGcd (GcdTicks). The GCD while 過熱 is active.</summary>
    private double MachinistGcdSeconds(ActorState actor, AbilityDefinition ability, double seconds)
    {
        var overheated = Gameplay.Number(ability, "overheatedGcdSeconds");
        return overheated > 0 && ActiveStatus(actor, "過熱") is not null ? overheated : seconds;
    }

    /// <summary>Hook: Kit.cs GaugeRestriction and GaugeTransactions (instead of GaugeMap(ability, "gaugeCost")).</summary>
    private IEnumerable<(string Id, int Amount)> MachinistCostMap(ActorState actor, AbilityDefinition ability)
    {
        var free = Gameplay.Text(ability, "freeWithStatus");
        if (free.Length > 0 && ActiveStatus(actor, free) is not null)
            return [];
        if (ability.Gameplay.ValueKind == JsonValueKind.Object && ability.Gameplay.TryGetProperty("summonFromGauge", out var summon) && summon.ValueKind == JsonValueKind.Object)
        {
            var gauge = PropText(summon, "gauge");
            return [(gauge, Math.Max((int)Prop(summon, "minimum", 50), actor.Gauge(gauge)))];
        }
        return GaugeMap(ability, "gaugeCost");
    }

    /// <summary>Hook: head of Kit.cs GaugeTransactions (before the generic spend and gain). Never changes an ability without the keys.</summary>
    private void MachinistUse(ActorState actor, AbilityDefinition ability)
    {
        if (ability.Gameplay.ValueKind != JsonValueKind.Object) return;
        var g = ability.Gameplay;
        var free = Gameplay.Text(ability, "freeWithStatus");
        if (free.Length > 0 && ActiveStatus(actor, free) is { } prep)
            actor.Statuses.Remove(prep.Id);
        foreach (var d in StatusDefinitions(ability, "levelStatus"))   // a status granted only from a level (Trait 608: 槍管加熱 also grants 全金屬爆發預備 at Lv100)
        {
            if (actor.PermanentLevel < Prop(d, "fromLevel", 1) || PropText(d, "id") is not { Length: > 0 } statusId) continue;
            actor.Statuses[statusId] = new KitStatus { Id = statusId, SourceId = actor.Id, AbilityId = ability.Id, Definition = d, StartedAt = Tick,
                ExpiresAt = Tick + Seconds(Prop(d, "seconds", 30)), Stacks = 1 };
        }
        var stack = Gameplay.Text(ability, "consumesStatusStack");
        if (stack.Length > 0 && ActiveStatus(actor, stack) is { } status && --status.Stacks <= 0) actor.Statuses.Remove(status.Id);
        if (g.TryGetProperty("cooldownReduction", out var reduction) && reduction.ValueKind == JsonValueKind.Object)
            foreach (var p in reduction.EnumerateObject()) if (p.Value.ValueKind == JsonValueKind.Number) ReduceCharge(actor, p.Name, p.Value.GetDouble());
        if (g.TryGetProperty("summonFromGauge", out var summon) && summon.ValueKind == JsonValueKind.Object)
        {
            var seconds = StatusDefinitions(ability, "applyStatus").Select(d => Prop(d, "seconds")).FirstOrDefault();
            Machinist(actor).Summon = new(PropText(summon, "status"), PropText(summon, "strikeAbility"), actor.Gauge(PropText(summon, "gauge")), Tick + Seconds(seconds));
        }
        if (Gameplay.Text(ability, "endsSummon") is { Length: > 0 } ends)
        {
            Machinist(actor).Summon = null;
            actor.Statuses.Remove(ends);
        }
    }

    private void MachinistHit(ActorState actor, AbilityDefinition ability, IReadOnlyCollection<EnemyState> targets)
    {
        if (Gameplay.Flag(ability, "weaponskill") && Machinist(actor).Wildfire is { } w && w.ExpiresAt > Tick &&
            targets.Contains(w.Target) && w.Hits < w.MaxHits)
            Machinist(actor).Wildfire = w with { Hits = w.Hits + 1 };
    }

    /// <summary>Shortens the charge recast of a cooldown group and republishes readiness (the mirror of SpendCharge).</summary>
    private void ReduceCharge(ActorState actor, string key, double seconds)
    {
        if (!actor.ChargesFullAt.TryGetValue(key, out var full) || full <= Tick) return;
        full = Math.Max(Tick, full - Seconds(seconds));
        actor.ChargesFullAt[key] = full;
        foreach (var owned in Acquired(actor).Where(a => CooldownKey(a) == key))
        {
            var recast = Seconds(Value(actor, owned, "cooldownSeconds", 0));
            var available = ChargesAvailable(actor, owned);
            if (available > 0) actor.Cooldowns.Remove(owned.Id);
            else actor.StartCooldown(owned.Id, Tick, Math.Max(1, full - (MaxCharges(actor, owned) - 1) * recast - Tick));
        }
    }

    /// <summary>Hook: Casting.cs UseUtility after GaugeRestriction. 起爆 (detonates).</summary>
    private CombatCommandResult? MachinistUtility(ActorState actor, AbilityDefinition ability, string? targetId)
    {
        if (Gameplay.Flag(ability, "startsWildfire"))
        {
            var id = targetId == actor.Id || targetId == null ? actor.TargetId : targetId;
            if (id == null || !enemies.TryGetValue(id, out var enemy) || !enemy.Attackable || !CanReachSpellTarget(actor, ability, enemy.Position))
                return new(false, "invalid-living-target");
            var seconds = StatusDefinitions(ability, "applyStatus").Select(d => Prop(d, "seconds")).First();
            Machinist(actor).Wildfire = new(ability.Id, enemy, Tick + Seconds(seconds), 0, (int)Gameplay.Number(ability, "wildfireMaxHits", 6));
            FinishUtility(actor, ability, id);
            return new(true, "accepted");
        }
        if (Gameplay.Text(ability, "detonates") != "wildfire") return null;
        if (Machinist(actor).Wildfire is null) return new(false, "requires-wildfire");
        DetonateWildfire(actor);
        FinishUtility(actor, ability, targetId);
        return new(true, "accepted");
    }

    private EnemyState? PetTarget(ActorState actor, string? enemyId) =>
        enemyId is { Length: > 0 } && enemies.TryGetValue(enemyId, out var e) && e.Attackable ? e : NearestEnemy(actor);

    private void DetonateWildfire(ActorState actor)
    {
        if (Machinist(actor).Wildfire is not { } w) return;
        Machinist(actor).Wildfire = null;
        actor.Statuses.Remove("wildfire");
        var ability = catalog.Ability(w.AbilityId);
        var enemy = w.Target;
        if (w.Hits <= 0 || !enemy.Attackable || !ReferenceEquals(enemies.GetValueOrDefault(enemy.Definition.Id), enemy)) return;
        var amount = Value(actor, ability, "wildfirePotencyPerHit") * w.Hits * actor.WeaponMultiplier * OutgoingMultiplier(actor, ability) * EnemyTakenMultiplier(enemy);
        DamageEnemy(enemy, actor, ability, (int)Math.Round(amount), actor.Id + ":wildfire");
    }

    /// <summary>Hook: Kit.cs UpdateKit (first line). Wildfire and summon expiry.</summary>
    private void MachinistUpkeep(ActorState actor)
    {
        if (Machinist(actor).Wildfire is { } w && w.ExpiresAt <= Tick) DetonateWildfire(actor);
        if (Machinist(actor).Summon is not { } run || run.ExpiresAt > Tick) return;
        Machinist(actor).Summon = null;
        actor.Statuses.Remove(run.StatusId);
        if (!actor.Abilities.ContainsKey(run.StrikeAbilityId)) return;
        var strike = catalog.Ability(run.StrikeAbilityId);
        if (actor.Health <= 0 || PetTarget(actor, actor.TargetId) is not { } enemy) return;
        var potency = Value(actor, strike, "potency") * (1 + StrikeScale(run.Spent));
        DamageEnemy(enemy, actor, strike, (int)Math.Round(potency * actor.WeaponMultiplier * OutgoingMultiplier(actor, strike) * EnemyTakenMultiplier(enemy)),
            actor.Id + ":pet-strike");
    }
}
