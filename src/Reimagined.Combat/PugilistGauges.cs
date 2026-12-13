using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.Combat;

/// <summary>
/// E27 lane rotation-PGL: three data-keyed gauge rules that the PGL 格鬥士 / MNK 武僧 kit (data/jobs/pugilist-starter.json) needs and the
/// generic engine did not have. No ability id appears here; an ability without these keys is unchanged (every method is a no-op).
/// <list type="bullet">
/// <item><c>gaugePotencyBonus</c> {gauge: bonus}: when the hit resolves with the gauge at 1 or more, the potency rises by the bonus and one
/// point of the gauge is spent (TC Action 54 [18-100]「盜龍功力狀態中威力：460」= 260 + 200, Action 56 [30-100] 380 / flank 440 = 230/290 + 150,
/// Action 53 [50-100] 380 = 180 + 200; the bonus values are the TC status-effect lines「盜龍功力效果：正拳的威力提升200」etc.). Spending one
/// point per use is INFERRED (Action 66「追加效果：2階猛虎功力」gives two points for two 崩拳); the sheets do not state it.</item>
/// <item><c>gaugeGainInStatus</c> {"status": name, "gain": {gauge: amount}}: the gain applies only when the named self status is active
/// before the action changes it (Action 74 雙龍腳「魔猿身形狀態中追加效果：魔猿功力」).</item>
/// <item><c>outOfCombatGaugeGain</c> {gauge: amount}: usable only out of combat; adds the amount and starts the global recast
/// (Action 36940 鐵山鬥氣「自身處於非戰鬥狀態時直接獲得5階鬥氣」「該能力類技能發動後，戰技與魔法也會進入冷卻時間」). The in-combat gain per use
/// is not in the tooltip (OPEN), so in combat the action stays closed ("requires-out-of-combat"). The AI uses it when it has no enemy.</item>
/// </list>
/// Hooks (one line each, see work/e27/lanes/rotation-PGL/STATUS.md): Casting.cs potency, Kit.cs GaugeTransactions, Casting.cs UseUtility,
/// RoleRotation.cs PlanRole (no enemy), GameplayKeys.cs three rows.
/// </summary>
public sealed partial class CombatWorld
{
    private static IEnumerable<(string Id, int Amount)> GaugeAmounts(JsonElement map)
    {
        if (map.ValueKind != JsonValueKind.Object) yield break;
        foreach (var p in map.EnumerateObject()) if (p.Value.ValueKind == JsonValueKind.Number) yield return (p.Name, (int)p.Value.GetDouble());
    }

    /// <summary>Potency added by gaugePotencyBonus; spends one point of each gauge that paid a bonus.</summary>
    private double GaugePotencyBonus(ActorState actor, AbilityDefinition ability)
    {
        if (ability.Gameplay.ValueKind != JsonValueKind.Object || !ability.Gameplay.TryGetProperty("gaugePotencyBonus", out var map)) return 0;
        var bonus = 0.0;
        foreach (var (id, amount) in GaugeAmounts(map))
        {
            var value = actor.Gauge(id);
            if (value < 1) continue;
            bonus += amount;
            actor.SetGauge(id, value - 1);
        }
        return bonus;
    }

    /// <summary>gaugeGainInStatus: the gain when the named self status is active (read before the action replaces it).</summary>
    private void GaugeGainInStatus(ActorState actor, AbilityDefinition ability)
    {
        if (ability.Gameplay.ValueKind != JsonValueKind.Object || !ability.Gameplay.TryGetProperty("gaugeGainInStatus", out var rule) ||
            rule.ValueKind != JsonValueKind.Object) return;
        var status = PropText(rule, "status");
        if (status.Length == 0 || ActiveStatus(actor, status) is null || !rule.TryGetProperty("gain", out var gain)) return;
        foreach (var (id, amount) in GaugeAmounts(gain)) AddGauge(actor, id, amount);
    }

    /// <summary>
    /// outOfCombatGaugeGain from UseUtility. Null when the ability has no such key. Refused in combat, while the global recast runs or when
    /// every named gauge is already full; otherwise the gauges are filled, the global recast starts and the caller finishes the utility.
    /// </summary>
    private CombatCommandResult? OutOfCombatGaugeUse(ActorState actor, AbilityDefinition ability)
    {
        if (ability.Gameplay.ValueKind != JsonValueKind.Object || !ability.Gameplay.TryGetProperty("outOfCombatGaugeGain", out var map)) return null;
        if (InCombat()) return new(false, "requires-out-of-combat");
        if (actor.Cast is not null || actor.NextCastAt > Tick) return new(false, "actor-busy");
        var gains = GaugeAmounts(map).Where(g => GaugeMaximum(actor, g.Id) > 0).ToArray();
        if (gains.Length == 0 || gains.All(g => actor.Gauge(g.Id) >= GaugeMaximum(actor, g.Id))) return new(false, "gauge-full");
        foreach (var (id, amount) in gains)
        {
            var before = actor.Gauge(id);
            AddGauge(actor, id, amount);
            if (actor.Gauge(id) > before) Emit("resource-gained", actor.Id, null, ability.Id, actor.Gauge(id) - before, SourceAction(ability), null, id);
        }
        // The global recast this ability triggers: the generic 2.5 s (gcdSeconds / trait keys of the ability apply; whether 疾風迅雷 shortens it is OPEN).
        actor.SharedRecastStartedAt = Tick;
        actor.NextCastAt = Tick + GcdTicks(actor, ability);
        return new(true, "accepted");
    }

    /// <summary>AI with no enemy and out of combat: use an owned outOfCombatGaugeGain ability whose gauge is not full.</summary>
    private void PlanOutOfCombatGauge(ActorState actor, IReadOnlyList<AbilityDefinition> owned)
    {
        if (InCombat()) return;
        foreach (var ability in owned)
        {
            if (ability.Gameplay.ValueKind != JsonValueKind.Object || !ability.Gameplay.TryGetProperty("outOfCombatGaugeGain", out var map)) continue;
            if (!GaugeAmounts(map).Any(g => GaugeMaximum(actor, g.Id) > 0 && actor.Gauge(g.Id) < GaugeMaximum(actor, g.Id))) continue;
            if (RoleUse(actor, ability, actor.Id, "pgl.out-of-combat-gauge")) return;
        }
    }
}
