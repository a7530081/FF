using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.Combat;

/// <summary>
/// E28 lane kit-MCH: the gauge, status and pet rules the 機工士 kit (data/jobs/e28-kits/MCH) needs and the generic engine did not have. No ability
/// id appears here: every rule is keyed by data, and an ability without these keys is untouched (every method is a no-op then). Pattern of
/// work/e27/lanes/rotation-PGL (PugilistGauges.cs). Hooks: work/e27/lanes/kit-MCH/HOOKS.md (one line each, or run tools/e28/mch_apply_hooks.py).
/// <list type="bullet">
/// <item>Status property <c>potencyBonus</c> + <c>potencyBonusTag</c>: a self status adds flat potency to abilities carrying the tag
/// (TC Action 17209 [30-100] 過熱效果：自身發動的單體戰技威力提高20, 僅對機工士特職技能有效; tag "mch-single" marks the single-target MCH weaponskills).</item>
/// <item><c>consumesStatusStack</c> (name): one stack of the status per use (過熱 has 5 stacks, TC Status 2688 max stacks 5; 高熱衝擊波 / 烈焰彈 / 自動連弩
/// need it, Action cost type 10). One stack per use is INFERRED from the 5 stacks / 10 s: the sheets do not state it.</item>
/// <item><c>cooldownReduction</c> {group: seconds}: shortens the charge recast of a cooldown group (TC Action 7410 追加效果：虹吸彈和跳彈射擊的冷卻時間縮短15秒).</item>
/// <item><c>overheatedGcdSeconds</c>: the GCD of the action while 過熱 is active. 1.5 s is WEB-INFORMED (The Balance MCH basic guide: Hypercharge
/// forces a 1.5 s GCD, 3 GCDs = 7.5 s); the TC Action rows say recast 2.5 and the Status 2688 text has no number (OPEN).</item>
/// <item><c>levelStatus</c>: a status granted on use only from a level (the weaponskill-only <c>procStatus</c> path does not run for utilities).</item>
/// <item><c>freeWithStatus</c> (name): the gauge cost of the action is waived while the status is active and the status is consumed
/// (TC Status 3864 超荷預備「可以發動超荷」; consumed on use is INFERRED).</item>
/// <item><c>summonFromGauge</c> {gauge, minimum, maximum, status, strikeAbility}: spends the WHOLE gauge (at least the minimum, TC cost type 62 value 50 /
/// 發動條件：電能50點以上) and records the summon; <c>endsSummon</c> ends it with <c>petPotencyScalesWithGauge</c> (Overdrive potency 340~680 /
/// 160~320 from 50~100 gauge; the linear scale is INFERRED, tooltip: 該技能的威力受設置車型浮游砲塔時消耗的電能影響). At expiry the same strike fires by
/// itself (tooltip: 運轉時間結束時，...會自動執行該技能). The summon's own attacks (齊射 35~70, 手臂拳 etc.) have no interval in the local text: OPEN, not modelled.</item>
/// <item><c>startsWildfire</c> / <c>wildfirePotencyPerHit</c> / <c>wildfireMaxHits</c> / <c>detonates</c>: the Wildfire hit counter (TC Action 2878: potency
/// grows per weaponskill that hits the target during the 10 s, at most 6 hits, 100 per hit, 240 from Lv78 via Trait 293). The status sits on the caster
/// (single target model, INFERRED); expiry or 起爆 deals hits x per-hit potency.</item>
/// </list>
/// </summary>
public sealed partial class CombatWorld
{
    private sealed record WildfireRun(string AbilityId, string EnemyId, long ExpiresAt, int Hits, int MaxHits);
    private sealed record SummonRun(string StatusId, string StrikeAbilityId, int Spent, long ExpiresAt);

    private readonly Dictionary<string, WildfireRun> machinistWildfire = new(StringComparer.Ordinal);
    private readonly Dictionary<string, SummonRun> machinistSummon = new(StringComparer.Ordinal);
    private readonly Dictionary<string, long> machinistFreeUse = new(StringComparer.Ordinal);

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
        if (Gameplay.Flag(ability, "petPotencyScalesWithGauge") && machinistSummon.TryGetValue(actor.Id, out var run))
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
        if (free.Length > 0 && (machinistFreeUse.GetValueOrDefault(actor.Id + "|" + ability.Id, -1) == Tick || ActiveStatus(actor, free) is not null))
            return [];
        if (ability.Gameplay.ValueKind == JsonValueKind.Object && ability.Gameplay.TryGetProperty("summonFromGauge", out var summon) && summon.ValueKind == JsonValueKind.Object)
        {
            var gauge = PropText(summon, "gauge");
            return [(gauge, Math.Max((int)Prop(summon, "minimum", 50), actor.Gauge(gauge)))];
        }
        return GaugeMap(ability, "gaugeCost");
    }

    /// <summary>Hook: head of Kit.cs GaugeTransactions (before the generic spend and gain). Never changes an ability without the keys.</summary>
    private void MachinistUse(ActorState actor, AbilityDefinition ability, bool combo)
    {
        if (ability.Gameplay.ValueKind != JsonValueKind.Object) return;
        var g = ability.Gameplay;
        var free = Gameplay.Text(ability, "freeWithStatus");
        if (free.Length > 0 && ActiveStatus(actor, free) is { } prep)
        {
            actor.Statuses.Remove(prep.Id);
            machinistFreeUse[actor.Id + "|" + ability.Id] = Tick;
        }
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
            machinistSummon[actor.Id] = new(PropText(summon, "status"), PropText(summon, "strikeAbility"), actor.Gauge(PropText(summon, "gauge")), Tick + Seconds(seconds));
        }
        if (Gameplay.Text(ability, "endsSummon") is { Length: > 0 } ends)
        {
            machinistSummon.Remove(actor.Id);
            actor.Statuses.Remove(ends);
        }
        if (Gameplay.Flag(ability, "startsWildfire"))
        {
            var seconds = StatusDefinitions(ability, "applyStatus").Select(d => Prop(d, "seconds")).FirstOrDefault();
            machinistWildfire[actor.Id] = new(ability.Id, actor.TargetId ?? "", Tick + Seconds(seconds), 0, (int)Gameplay.Number(ability, "wildfireMaxHits", 6));
        }
        else if (Gameplay.Flag(ability, "weaponskill") && machinistWildfire.TryGetValue(actor.Id, out var w) && w.ExpiresAt > Tick &&
                 w.EnemyId == actor.TargetId && w.Hits < w.MaxHits)
            machinistWildfire[actor.Id] = w with { Hits = w.Hits + 1 };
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
        if (Gameplay.Text(ability, "detonates") != "wildfire") return null;
        if (!machinistWildfire.ContainsKey(actor.Id)) return new(false, "requires-wildfire");
        DetonateWildfire(actor);
        FinishUtility(actor, ability, targetId);
        return new(true, "accepted");
    }

    private EnemyState? PetTarget(ActorState actor, string? enemyId) =>
        enemyId is { Length: > 0 } && enemies.TryGetValue(enemyId, out var e) && e.Attackable ? e : NearestEnemy(actor);

    private void DetonateWildfire(ActorState actor)
    {
        if (!machinistWildfire.Remove(actor.Id, out var w)) return;
        actor.Statuses.Remove("wildfire");
        var ability = catalog.Ability(w.AbilityId);
        if (w.Hits <= 0 || PetTarget(actor, w.EnemyId) is not { } enemy) return;
        var amount = Value(actor, ability, "wildfirePotencyPerHit") * w.Hits * actor.WeaponMultiplier * OutgoingMultiplier(actor, ability) * EnemyTakenMultiplier(enemy);
        DamageEnemy(enemy, actor, ability, (int)Math.Round(amount), actor.Id + ":wildfire");
    }

    /// <summary>Hook: Kit.cs UpdateKit (first line). Wildfire and summon expiry.</summary>
    private void MachinistUpkeep(ActorState actor)
    {
        if (machinistWildfire.TryGetValue(actor.Id, out var w) && w.ExpiresAt <= Tick) DetonateWildfire(actor);
        if (!machinistSummon.TryGetValue(actor.Id, out var run) || run.ExpiresAt > Tick) return;
        machinistSummon.Remove(actor.Id);
        actor.Statuses.Remove(run.StatusId);
        var strike = catalog.Ability(run.StrikeAbilityId);
        if (actor.Health <= 0 || PetTarget(actor, actor.TargetId) is not { } enemy) return;
        var potency = Value(actor, strike, "potency") * (1 + StrikeScale(run.Spent));
        DamageEnemy(enemy, actor, strike, (int)Math.Round(potency * actor.WeaponMultiplier * OutgoingMultiplier(actor, strike) * EnemyTakenMultiplier(enemy)),
            actor.Id + ":pet-strike");
    }
}
