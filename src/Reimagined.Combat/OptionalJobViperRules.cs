// Adapted from work/e27/lanes/kit-VPR/kit-VPR.patch, ViperRules.cs.
// Only the isolated job catalogue enters these handlers. See the optional-jobs audit for source limits.
using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.Combat;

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
