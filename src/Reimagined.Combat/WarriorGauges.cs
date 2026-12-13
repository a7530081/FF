using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.Combat;

/// <summary>
/// E28 lane kit-WAR: the Warrior rules the generic engine cannot express with existing gameplay keys. They are read from the kit block
/// "e28Rules" of data/jobs/e28-kits/WAR/curated/war.kit.json (ability ids are data, never code); a job without that block is unchanged.
/// <list type="bullet">
/// <item><c>costWaivers</c>: while the named status is active, the listed abilities cost no gauge and spend one stack of it
/// (Status 1177 / Action 7389: 不需要消耗獸魂就可以發動裂石飛環與地毀人亡; only those two consume the stacks, not every weaponskill).</item>
/// <item><c>damageMultipliers</c>: an outgoing multiplier on the listed abilities while the status is active (forced crit/direct hit, factor OPEN).</item>
/// <item><c>onUse</c>: after the listed abilities resolve and from a level: grantStatus (status with a level gate, which applyStatus lacks),
/// reduceCooldown (戰嚎 -5 s), addStack (原初的搏動 up to 3, then the next status).</item>
/// <item><c>sharedCooldowns</c>: abilities that share one recast (動亂 / 群山隆起; 原初的直覺 / 原初的勇猛 / 原初的血氣).</item>
/// </list>
/// Hooks (HOOKS.md): Kit.cs GaugeRestriction, Kit.cs GaugeTransactions, Casting.cs outgoing multiplier. Each carries the marker comment of HOOKS.md.
/// </summary>
public sealed partial class CombatWorld
{
    private static readonly JsonSerializerOptions WarJson = new();

    private JsonElement? WarRules(ActorState actor) =>
        catalog.Kits.TryGetValue(actor.JobId, out var kit) && kit.AdditionalData is { } extra && extra.TryGetValue("e28Rules", out var rules) &&
        rules.ValueKind == JsonValueKind.Object ? rules : null;

    private static bool WarListed(JsonElement rule, string key, string abilityId) =>
        rule.TryGetProperty(key, out var list) && list.ValueKind == JsonValueKind.Array && list.EnumerateArray().Any(e => e.GetString() == abilityId);

    private static IEnumerable<JsonElement> WarRuleList(JsonElement rules, string key) =>
        rules.TryGetProperty(key, out var list) && list.ValueKind == JsonValueKind.Array ? list.EnumerateArray() : [];

    private JsonElement? WarWaiver(ActorState actor, AbilityDefinition ability)
    {
        if (WarRules(actor) is not { } rules) return null;
        foreach (var rule in WarRuleList(rules, "costWaivers"))
            if (WarListed(rule, "abilities", ability.Id) && rule.TryGetProperty("status", out var s) && ActiveStatus(actor, s.GetString()!) is not null) return rule;
        return null;
    }

    /// <summary>Null = no rule applies (the normal restriction runs). "" = a waiver applies and nothing else restricts the ability. Otherwise the reason.</summary>
    private string? WarKitRestriction(ActorState actor, AbilityDefinition ability)
    {
        if (WarWaiver(actor, ability) is null) return null;
        // the waived abilities carry no requiresGauge / requiresStatus / requiresCombat (checked by the lane test)
        return "";
    }

    private double WarKitOutgoing(ActorState actor, AbilityDefinition ability)
    {
        if (WarRules(actor) is not { } rules) return 1;
        var result = 1.0;
        foreach (var rule in WarRuleList(rules, "damageMultipliers"))
            if (WarListed(rule, "abilities", ability.Id) && rule.TryGetProperty("status", out var s) && ActiveStatus(actor, s.GetString()!) is not null)
                result *= rule.GetProperty("multiplier").GetDouble();
        return result;
    }

    private void WarGrantStatus(ActorState actor, AbilityDefinition ability, JsonElement spec, int stacks = 1)
    {
        var id = spec.GetProperty("id").GetString()!;
        var seconds = spec.GetProperty("seconds").GetDouble();
        var definition = JsonSerializer.SerializeToElement(new { id, name = spec.GetProperty("name").GetString(), sourceStatusId = spec.GetProperty("sourceStatusId").GetInt32(), target = "self", seconds });
        actor.Statuses[id] = new KitStatus { Id = id, SourceId = actor.Id, AbilityId = ability.Id, Definition = definition, StartedAt = Tick,
            ExpiresAt = Tick + Seconds(seconds), Stacks = stacks, NextTickAt = Tick + 3 * TicksPerSecond };
        Emit("status-applied", actor.Id, actor.Id, ability.Id, (int)seconds, SourceAction(ability), null, id);
    }

    private void WarReduceCooldown(ActorState actor, string targetId, double seconds)
    {
        if (!actor.Abilities.ContainsKey(targetId)) return;
        var target = catalog.Ability(targetId);
        var key = CooldownKey(target);
        var full = actor.ChargesFullAt.GetValueOrDefault(key);
        if (full <= Tick) return;
        full = Math.Max(Tick, full - Seconds(seconds));
        actor.ChargesFullAt[key] = full;
        var maximum = MaxCharges(actor, target);
        var recast = Seconds(Value(actor, target, "cooldownSeconds", 0));
        var available = Math.Max(0, maximum - (int)Math.Ceiling((full - Tick) / (double)Math.Max(1, recast)));
        var readyAt = available > 0 ? Tick : full - (maximum - 1) * recast;
        foreach (var owned in Acquired(actor).Where(a => CooldownKey(a) == key))
        {
            if (readyAt > Tick) actor.StartCooldown(owned.Id, Tick, readyAt - Tick);
            else { actor.Cooldowns.Remove(owned.Id); actor.CooldownStarts[owned.Id] = Tick; }
        }
    }

    /// <summary>
    /// Replaces GaugeTransactions for an ability the rules name (returns false for every other ability, so the normal path runs unchanged):
    /// the normal spend / gain / combo gain / consumesStatus steps, minus the cost when a waiver applies, then the onUse effects and the shared recasts.
    /// </summary>
    private bool WarKitTransactions(ActorState actor, AbilityDefinition ability, bool combo)
    {
        if (WarRules(actor) is not { } rules) return false;
        var waiver = WarWaiver(actor, ability);
        var onUse = WarRuleList(rules, "onUse").Where(r => WarListed(r, "abilities", ability.Id) && actor.PermanentLevel >= (r.TryGetProperty("fromLevel", out var f) ? f.GetInt32() : 1)).ToArray();
        var shared = WarRuleList(rules, "sharedCooldowns").Where(g => g.EnumerateArray().Any(e => e.GetString() == ability.Id)).ToArray();
        if (waiver is null && onUse.Length == 0 && shared.Length == 0) return false;
        if (waiver is null)
            foreach (var (id, amount) in GaugeMap(ability, "gaugeCost")) actor.SetGauge(id, Math.Max(0, actor.Gauge(id) - amount));
        foreach (var (id, amount) in GaugeMap(ability, "gaugeGain")) AddGauge(actor, id, amount);
        if (combo && actor.PermanentLevel >= Gameplay.Number(ability, "comboGaugeGainFromLevel"))
            foreach (var (id, amount) in GaugeMap(ability, "comboGaugeGain")) AddGauge(actor, id, amount);
        var consumed = Gameplay.Text(ability, "consumesStatus");
        if (consumed.Length > 0 && ActiveStatus(actor, consumed) is { } used) actor.Statuses.Remove(used.Id);
        foreach (var rule in onUse)
        {
            if (rule.TryGetProperty("whileStatus", out var needed) && ActiveStatus(actor, needed.GetString()!) is null) continue;
            if (rule.TryGetProperty("grantStatus", out var grant)) WarGrantStatus(actor, ability, grant);
            if (rule.TryGetProperty("reduceCooldown", out var cut)) WarReduceCooldown(actor, cut.GetProperty("ability").GetString()!, cut.GetProperty("seconds").GetDouble());
            if (rule.TryGetProperty("addStack", out var add))
            {
                var spec = add.GetProperty("status");
                var id = spec.GetProperty("id").GetString()!;
                var stacks = (actor.Statuses.TryGetValue(id, out var existing) && existing.ExpiresAt > Tick ? existing.Stacks : 0) + 1;
                if (stacks >= add.GetProperty("max").GetInt32())
                {
                    actor.Statuses.Remove(id);
                    var onMax = add.GetProperty("onMax");
                    WarGrantStatus(actor, ability, onMax.GetProperty("grantStatus"));
                }
                else WarGrantStatus(actor, ability, spec, stacks);
            }
        }
        foreach (var group in shared)
        {
            var seconds = Value(actor, ability, "cooldownSeconds", 0);
            foreach (var other in group.EnumerateArray().Select(e => e.GetString()!).Where(id => id != ability.Id && actor.Abilities.ContainsKey(id)))
                actor.StartCooldown(other, Tick, Seconds(seconds));
        }
        // a waiver spends one stack of its status after the onUse rules read it (the third 裂石飛環 still counts for 原初的搏動)
        if (waiver is { } w && w.TryGetProperty("consumeStack", out var cs) && cs.ValueKind == JsonValueKind.True &&
            ActiveStatus(actor, w.GetProperty("status").GetString()!) is { } stack && --stack.Stacks <= 0) actor.Statuses.Remove(stack.Id);
        return true;
    }
}
