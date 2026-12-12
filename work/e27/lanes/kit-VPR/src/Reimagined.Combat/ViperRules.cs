using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.Combat;

/// <summary>
/// E28 lane kit-VPR: the data-keyed rules the VPR 毒蛇劍士 kit (data/jobs/e28-kits/VPR, tier B) needs and the generic engine did not have.
/// No ability id appears here; an ability without these keys is unchanged (every method is a no-op), and every member carries the Vpr prefix so a
/// sibling kit lane's partial CombatWorld file cannot collide with it. Keys (all TC-derived, see data/jobs/e28-kits/VPR/README.md):
/// <list type="bullet">
/// <item><c>vprRequiresCombo</c> (bool): the action is refused unless the engine's native combo holds (previous non-combo-preserving weaponskill is one of
/// its <c>comboAfter</c> ids, inside the window). TC: "滿足發動條件後，X 變為 Y" - the follow-up button exists only after its trigger hit; the unmodified engine
/// only raises the potency (ComboReady) and would let the automatic planner fall back to e.g. 參之牙【側擊】 out of order.</item>
/// <item><c>vprBoostStatus</c> (self status id) + <c>vprBoostBonus</c> (number): additive potency while the status is up (TC 「蛇銳牙【咬創】狀態中威力：280」 vs
/// 180, 「銳牙【側擊】狀態下威力提升100」, 「雙銳牙【連擊】狀態中威力：170」 vs 120, 「使用祖靈降臨後發動該技能，威力提高到680」 vs 480). Read before the
/// action consumes the status (Casting.cs resolves damage before GaugeTransactions).</item>
/// <item><c>vprAlsoConsumes</c> (status ids): further self statuses removed when the action resolves (TC 祖靈大蛇牙「發動後祖靈降臨狀態消失」); consumesStatus
/// takes only one.</item>
/// <item><c>vprCostWaiver</c> {gauge, amount, status}: costs <c>amount</c> of the gauge unless the self status is up, in which case the status is consumed
/// instead (TC 祖靈降臨「發動條件：靈力值50點」; status 祖靈降臨預備「發動祖靈降臨不消耗靈力值」, granted by 蛇靈氣 from Lv90). gaugeCost cannot express "or".</item>
/// <item>status property <c>gcdMultiplier</c> (on a status inside applyStatus): multiplies the GCD this actor starts while the status is up (TC 疾速「戰技與魔法的
/// 詠唱及冷卻時間縮短15%」 = 0.85). The generic hasteMultiplier key belongs to a stand-alone utility, not to a weaponskill's side effect.</item>
/// </list>
/// Hooks (one line each, see work/e27/lanes/kit-VPR/HOOKS.md): GameplayKeys.cs five rows, Casting.cs potency, Kit.cs GaugeRestriction, Kit.cs
/// GaugeTransactions, Kit.cs GcdTicks.
/// </summary>
public sealed partial class CombatWorld
{
    private static bool VprKey(AbilityDefinition ability, string key, out JsonElement value)
    {
        value = default;
        return ability.Gameplay.ValueKind == JsonValueKind.Object && ability.Gameplay.TryGetProperty(key, out value);
    }

    /// <summary>Potency after vprBoostStatus / vprBoostBonus (unchanged without the keys or without the status).</summary>
    private double VprPotency(ActorState actor, AbilityDefinition ability, double potency)
    {
        if (!VprKey(ability, "vprBoostStatus", out var status) || status.ValueKind != JsonValueKind.String) return potency;
        var bonus = Gameplay.Number(ability, "vprBoostBonus");
        return bonus > 0 && ActiveStatus(actor, status.GetString()!) is not null ? potency + bonus : potency;
    }

    /// <summary>The refusal reason for vprRequiresCombo / vprCostWaiver, or null. Called first in GaugeRestriction.</summary>
    private string? VprRestriction(ActorState actor, AbilityDefinition ability)
    {
        if (VprKey(ability, "vprRequiresCombo", out var combo) && combo.ValueKind == JsonValueKind.True && !ComboReady(actor, ability)) return "requires-combo";
        if (VprKey(ability, "vprCostWaiver", out var waiver) && waiver.ValueKind == JsonValueKind.Object)
        {
            var status = PropText(waiver, "status");
            if (ActiveStatus(actor, status) is null && actor.Gauge(PropText(waiver, "gauge")) < (int)Prop(waiver, "amount")) return "insufficient-" + PropText(waiver, "gauge");
        }
        return null;
    }

    /// <summary>Spends the waiver cost (the status when it is up, else the gauge) and removes vprAlsoConsumes statuses. Called first in GaugeTransactions.</summary>
    private void VprSpend(ActorState actor, AbilityDefinition ability)
    {
        if (VprKey(ability, "vprCostWaiver", out var waiver) && waiver.ValueKind == JsonValueKind.Object)
        {
            if (ActiveStatus(actor, PropText(waiver, "status")) is { } free) actor.Statuses.Remove(free.Id);
            else
            {
                var gauge = PropText(waiver, "gauge");
                actor.SetGauge(gauge, Math.Max(0, actor.Gauge(gauge) - (int)Prop(waiver, "amount")));
            }
        }
        if (VprKey(ability, "vprAlsoConsumes", out var also) && also.ValueKind == JsonValueKind.Array)
            foreach (var item in also.EnumerateArray())
                if (item.ValueKind == JsonValueKind.String && ActiveStatus(actor, item.GetString()!) is { } status) actor.Statuses.Remove(status.Id);
    }

    /// <summary>Product of the gcdMultiplier of the actor's active statuses (1 when none). Applied to the GCD seconds in GcdTicks.</summary>
    private double VprGcdMultiplier(ActorState actor)
    {
        var factor = 1.0;
        foreach (var status in ActiveStatuses(actor, Tick))
            factor *= Prop(status.Definition, "gcdMultiplier", 1);
        return factor;
    }
}
