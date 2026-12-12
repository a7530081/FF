using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.Combat;

/// <summary>
/// E28 lane kit-AST: the 占星術師 card / draw rules the generic kit engine (Kit.cs) did not have. The rules are kit data
/// (data/jobs/e28-kits/AST/ast.kit.json "astRules", keyed by ability id), so no ability id appears here and no new gameplay key is
/// needed; a job without "astRules" is unchanged (every method returns at once). Rule keys:
/// <list type="bullet">
/// <item><c>requiresGaugeZero</c> [gauge]: the action is refused while one of the gauges is above 0 (星極抽卡 only while the next draw is
/// not 靈極抽卡: TC 37017「發動後，該技能變為靈極抽卡」, 37018「發動後，該技能變為星極抽卡」).</item>
/// <item><c>gaugeClear</c> [gauge]: the gauges are set to 0 when the action resolves (a new draw replaces the card held in each
/// 出卡 slot: TC 37017/37018「出卡I變為…」; the loss of the unplayed card is INFERRED from one card per slot).</item>
/// <item><c>restoreManaPercent</c> N: MP += N% of maximum MP (TC 37017/37018「追加效果：恢復自身最大MP的20%」). The generic key
/// restoreManaFraction is the Black Mage Manafont branch in UseUtility and cannot be reused.</item>
/// <item><c>statusFromLevel</c> [{fromLevel, id, name, sourceStatusId, seconds}]: an extra self status from a trait level
/// (占卜 -> 神諭預備 from Lv92, Trait 632; 中間學派 -> 太陽星座預備 at Lv100, Trait 635). ApplyStatuses has no per-status level gate.</item>
/// </list>
/// Status property <c>castSecondsReduction</c> (光速「自身的魔法詠唱時間縮短2.5秒」): subtracted from a spell's cast while the status is
/// active (never below 0); weaponskills are unaffected.
/// Hooks (one line each, work/e27/lanes/kit-AST/HOOKS.md): Kit.cs GaugeRestriction, Kit.cs GaugeTransactions, Casting.cs CastDuration.
/// </summary>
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
