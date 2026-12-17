// Adapted from work/e27/lanes/kit-AST/kit-AST.patch, AstrologianGauges.cs.
// Only the isolated job catalogue enters these handlers. See the optional-jobs audit for source limits.
using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.Combat;

public sealed partial class CombatWorld
{
    private sealed record AstRule(int RestoreManaPercent, string[] RequiresGaugeZero, string[] GaugeClear, JsonElement[] StatusFromLevel);

    private readonly Dictionary<string, Dictionary<string, AstRule>> astRules = new(StringComparer.Ordinal);

    private AstRule? AstRuleFor(ActorState actor, AbilityDefinition ability)
    {
        if (!astRules.TryGetValue(actor.JobId, out var rules))
        {
            rules = new(StringComparer.Ordinal);
            if (catalog.Kits.TryGetValue(actor.JobId, out var kit) && kit.AdditionalData is { } extra &&
                extra.TryGetValue("astRules", out var data) && data.ValueKind == JsonValueKind.Object)
                foreach (var p in data.EnumerateObject())
                {
                    if (p.Value.ValueKind != JsonValueKind.Object) continue;
                    if (!catalog.Abilities.Any(a => a.Id == p.Name)) throw new InvalidDataException($"astRules: unknown ability {p.Name}");
                    static string[] Names(JsonElement o, string key) => o.TryGetProperty(key, out var v) && v.ValueKind == JsonValueKind.Array
                        ? v.EnumerateArray().Where(x => x.ValueKind == JsonValueKind.String).Select(x => x.GetString()!).ToArray() : [];
                    var statuses = p.Value.TryGetProperty("statusFromLevel", out var s) && s.ValueKind == JsonValueKind.Array
                        ? s.EnumerateArray().Where(x => x.ValueKind == JsonValueKind.Object && PropText(x, "id").Length > 0).Select(x => x.Clone()).ToArray() : [];
                    rules[p.Name] = new((int)Prop(p.Value, "restoreManaPercent"), Names(p.Value, "requiresGaugeZero"), Names(p.Value, "gaugeClear"), statuses);
                }
            astRules[actor.JobId] = rules;
        }
        return rules.GetValueOrDefault(ability.Id);
    }

    /// <summary>Hook in GaugeRestriction: refusal reason, or null.</summary>
    private string? AstGaugeRestriction(ActorState actor, AbilityDefinition ability)
    {
        if (AstRuleFor(actor, ability) is not { } rule) return null;
        foreach (var id in rule.RequiresGaugeZero)
            if (actor.Gauge(id) > 0) return "requires-no-" + id;
        return null;
    }

    /// <summary>Hook at the end of GaugeTransactions (every resolved action, GCD or oGCD): clears, MP, level-gated statuses.</summary>
    private void AstGaugeRules(ActorState actor, AbilityDefinition ability)
    {
        if (AstRuleFor(actor, ability) is not { } rule) return;
        foreach (var id in rule.GaugeClear) if (actor.Gauge(id) > 0) actor.SetGauge(id, 0);
        if (rule.RestoreManaPercent > 0 && actor.Mana < actor.MaxMana)
            actor.Mana = Math.Min(actor.MaxMana, actor.Mana + (int)Math.Floor(actor.MaxMana * rule.RestoreManaPercent / 100.0));
        foreach (var definition in rule.StatusFromLevel)
        {
            if (actor.PermanentLevel < Prop(definition, "fromLevel", 1)) continue;
            var id = PropText(definition, "id");
            var seconds = Prop(definition, "seconds");
            actor.Statuses[id] = new KitStatus { Id = id, SourceId = actor.Id, AbilityId = ability.Id, Definition = definition,
                StartedAt = Tick, ExpiresAt = Tick + Seconds(seconds), Stacks = 1, NextTickAt = Tick + 3 * TicksPerSecond };
            Emit("status-applied", actor.Id, actor.Id, ability.Id, (int)seconds, SourceAction(ability), null, id);
        }
    }

    /// <summary>Hook in CastDuration: seconds removed from a spell's cast by active statuses with castSecondsReduction (光速).</summary>
    private double AstCastReduction(ActorState actor, AbilityDefinition ability)
    {
        if (actor.Statuses.Count == 0 || Gameplay.Flag(ability, "weaponskill")) return 0;
        var reduction = 0.0;
        foreach (var s in actor.Statuses.Values)
            if (s.ExpiresAt > Tick && s.Stacks > 0) reduction += Prop(s.Definition, "castSecondsReduction");
        return reduction;
    }
}
