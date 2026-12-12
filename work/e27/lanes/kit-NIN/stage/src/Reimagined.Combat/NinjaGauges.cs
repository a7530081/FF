using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.Combat;

/// <summary>
/// E28 lane kit-NIN: data-keyed rules the ROG 雙劍士 / NIN 忍者 kit (data/jobs/e28-kits/NIN/overlay) needs and the generic engine did not
/// have. No ability id appears here; an ability without these keys is unchanged (every method is a no-op). Method names carry a
/// "Ninja" prefix so they cannot collide with other lanes' partial files (rotation-PGL PugilistGauges.cs uses gaugePotencyBonus).
/// <list type="bullet">
/// <item><c>spendGaugeForPotency</c> {gauge: bonus}: with the gauge at 1 or more the hit gains the bonus and spends one point
/// (TC Action 2255 [54-100]「風纏狀態下威力提升100」; one point per hit is INFERRED, the tooltip does not say how many are used).</item>
/// <item><c>potencyMultiplierWithStatus</c> {status, multiplier}: the potency is multiplied while the named self status is active
/// (TC Action 2264 活殺自在「在效果中發動的忍術威力提高30%」). The status itself is consumed by the ability's consumesStatus.</item>
/// <item><c>potencyInStatus</c> (number, level-bound to the generated "conditionalPotency.命水狀態中") with <c>potencyInStatusId</c> and
/// <c>potencyInStatusFromLevel</c>: from that level, while the named self status is active, the hit uses potencyInStatus and the status
/// ends (TC Action 7402 [88-100]「命水狀態中威力：500/550」, 36960「命水狀態中威力：850」, 16489「下一次發動的...」).</item>
/// <item><c>comboGaugeGainByLevel</c> {gauge: {level: extra}}: extra gauge on a met combo from that level (TC Traits 280 / 439:
/// 旋風刃・強甲破點突 combo 忍氣 10 at Lv78, 15 at Lv84; the extra is added to the +5 every 戰技 gives by Trait 165, INFERRED as not stacking).</item>
/// <item><c>gaugeGainFromLevel</c> {level: {gauge: amount}}: a gain that starts at a level (TC Action 2267 [90-100] 雷遁之術 → 月影雷獸預備).</item>
/// <item><c>clearsGauge</c> [gauge]: the action sets those gauges to 0 (TC 2267 [90-100]「發動近身攻擊戰技會導致該效果消失」).</item>
/// </list>
/// Hooks (one line each, work/e27/lanes/kit-NIN/HOOKS.md): Casting.cs potency, Kit.cs GaugeTransactions, GameplayKeys.cs one row.
/// </summary>
public sealed partial class CombatWorld
{
    private static bool NinjaObject(AbilityDefinition ability, string key, out JsonElement value)
    {
        value = default;
        return ability.Gameplay.ValueKind == JsonValueKind.Object && ability.Gameplay.TryGetProperty(key, out value);
    }

    /// <summary>Casting.cs hook: potency after the positional check, before buffs.</summary>
    private double NinjaPotency(ActorState actor, AbilityDefinition ability, double potency)
    {
        if (ability.Gameplay.ValueKind != JsonValueKind.Object) return potency;
        if (NinjaObject(ability, "potencyInStatus", out _) && actor.PermanentLevel >= Gameplay.Number(ability, "potencyInStatusFromLevel") &&
            Gameplay.Text(ability, "potencyInStatusId") is { Length: > 0 } boosted && ActiveStatus(actor, boosted) is { } boost)
        {
            potency = Value(actor, ability, "potencyInStatus", potency);
            actor.Statuses.Remove(boost.Id);
        }
        if (NinjaObject(ability, "spendGaugeForPotency", out var spend) && spend.ValueKind == JsonValueKind.Object)
            foreach (var p in spend.EnumerateObject())
            {
                if (p.Value.ValueKind != JsonValueKind.Number || actor.Gauge(p.Name) < 1) continue;
                potency += p.Value.GetDouble();
                actor.SetGauge(p.Name, actor.Gauge(p.Name) - 1);
            }
        if (NinjaObject(ability, "potencyMultiplierWithStatus", out var rule) && rule.ValueKind == JsonValueKind.Object &&
            PropText(rule, "status") is { Length: > 0 } status && ActiveStatus(actor, status) is not null)
            potency *= Prop(rule, "multiplier", 1);
        return potency;
    }

    /// <summary>Kit.cs GaugeTransactions hook: level-staged gains, combo extras by level and gauge clears.</summary>
    private void NinjaGaugeTransactions(ActorState actor, AbilityDefinition ability, bool combo)
    {
        if (ability.Gameplay.ValueKind != JsonValueKind.Object) return;
        if (NinjaObject(ability, "clearsGauge", out var clears) && clears.ValueKind == JsonValueKind.Array)
            foreach (var g in clears.EnumerateArray())
                if (g.ValueKind == JsonValueKind.String && actor.Gauge(g.GetString()!) > 0) actor.SetGauge(g.GetString()!, 0);
        if (NinjaObject(ability, "gaugeGainFromLevel", out var staged) && staged.ValueKind == JsonValueKind.Object)
            foreach (var step in staged.EnumerateObject())
                if (int.TryParse(step.Name, out var from) && actor.PermanentLevel >= from && step.Value.ValueKind == JsonValueKind.Object)
                    foreach (var g in step.Value.EnumerateObject())
                        if (g.Value.ValueKind == JsonValueKind.Number) AddGauge(actor, g.Name, (int)g.Value.GetDouble());
        if (combo && NinjaObject(ability, "comboGaugeGainByLevel", out var byLevel) && byLevel.ValueKind == JsonValueKind.Object)
            foreach (var gauge in byLevel.EnumerateObject())
            {
                if (gauge.Value.ValueKind != JsonValueKind.Object) continue;
                var extra = 0; var best = -1;
                foreach (var step in gauge.Value.EnumerateObject())
                    if (int.TryParse(step.Name, out var from) && from <= actor.PermanentLevel && from > best && step.Value.ValueKind == JsonValueKind.Number)
                    { best = from; extra = (int)step.Value.GetDouble(); }
                if (extra != 0) AddGauge(actor, gauge.Name, extra);
            }
    }
}
