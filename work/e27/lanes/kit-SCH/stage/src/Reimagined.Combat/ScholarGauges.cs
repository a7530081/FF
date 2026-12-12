using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.Combat;

/// <summary>
/// E28 kit lane SCH 學者: data-keyed rules the SCH kit needs and the generic engine lacks. They read the actor's own kit
/// (<c>e28Rules</c> in data/jobs/e28-kits/SCH/kit.json, the JobKit extension data); an actor whose kit has no <c>e28Rules</c> is
/// unchanged (every method is a no-op), so the rules are inert until ScholarKitOverlay loads that kit (OF_E28_KIT_SCH=1).
/// <list type="bullet">
/// <item><c>gaugeGainBlockedWhileStatus</c> {gauge: [status ids]}: no gain while a listed self status is active. 異想乙太 needs the fairy
/// (TC 7437「異想乙太獲得條件：自身處於戰鬥狀態，小仙女處於同行狀態」) and 轉化 sends the fairy away for 30 s (TC 3587). The fairy is not an
/// actor here; it is treated as present except while 轉化 lasts (INFERRED: the original fairy can also be absent before 朝日召喚).</item>
/// <item><c>extraGaugeGain</c> {abilityId: {gauge: n}}: a gain applied after a utility resolves, kept out of the gameplay
/// <c>gaugeGain</c> key so the generic gauge-generator planner does not treat 野戰治療陣 as an 異想乙太 generator (TC 188 [70-100]).</item>
/// <item><c>statusFromLevel</c> [{abilityId, fromLevel, status}]: a self status granted by a utility from a trait level (trait 627 連環計效果提高
/// 「對自身附加埋伏之毒預備狀態 持續時間：30秒」 at Lv92).</item>
/// <item><c>manaRestoreFraction</c> {abilityId: f}: MP += f x max MP after the utility (TC 166「恢復自身最大MP的20%」). The generic
/// <c>restoreManaFraction</c> key is the Black Mage Manafont branch (full MP, Astral Fire, Thunderhead) and does not fit.</item>
/// <item><c>utilityStatusTargetsEnemy</c> true: a spec utility whose status targets the enemy (連環計, 埋伏之毒) is aimed at the enemy, not at the
/// caster (SpecTarget picks the enemy only for potency/dotPotency today).</item>
/// </list>
/// Hooks, one line each (work/e27/lanes/kit-SCH/HOOKS.md H1-H3): JobResources.cs AddGauge, Kit.cs FinishUtility, SpecRotation.cs SpecTarget.
/// </summary>
public sealed partial class CombatWorld
{
    private JsonElement? E28Rules(ActorState actor) =>
        catalog.Kits.TryGetValue(actor.JobId, out var kit) && kit.AdditionalData is { } extra && extra.TryGetValue("e28Rules", out var rules) &&
        rules.ValueKind == JsonValueKind.Object ? rules : null;

    /// <summary>H1 (AddGauge): true when the gain must not happen (a listed status is active).</summary>
    private bool E28GaugeGainBlocked(ActorState actor, string gauge, int amount)
    {
        if (amount <= 0 || E28Rules(actor) is not { } rules || !rules.TryGetProperty("gaugeGainBlockedWhileStatus", out var map) ||
            !map.TryGetProperty(gauge, out var statuses) || statuses.ValueKind != JsonValueKind.Array) return false;
        foreach (var s in statuses.EnumerateArray())
            if (s.ValueKind == JsonValueKind.String && ActiveStatus(actor, s.GetString()!) is not null) return true;
        return false;
    }

    /// <summary>H2 (FinishUtility, after ExtendStatuses): extra gauge gains, level-gated self statuses and MP restoration.</summary>
    private void E28AfterUtility(ActorState actor, AbilityDefinition ability, string instance)
    {
        if (E28Rules(actor) is not { } rules) return;
        if (rules.TryGetProperty("extraGaugeGain", out var gains) && gains.TryGetProperty(ability.Id, out var gain) && gain.ValueKind == JsonValueKind.Object)
            foreach (var p in gain.EnumerateObject())
                if (p.Value.ValueKind == JsonValueKind.Number)
                {
                    var before = actor.Gauge(p.Name);
                    AddGauge(actor, p.Name, (int)p.Value.GetDouble());
                    if (actor.Gauge(p.Name) > before) Emit("resource-gained", actor.Id, null, ability.Id, actor.Gauge(p.Name) - before, SourceAction(ability), instance, p.Name);
                }
        if (rules.TryGetProperty("statusFromLevel", out var list) && list.ValueKind == JsonValueKind.Array)
            foreach (var rule in list.EnumerateArray())
            {
                if (PropText(rule, "abilityId") != ability.Id || actor.PermanentLevel < Prop(rule, "fromLevel", 1) ||
                    !rule.TryGetProperty("status", out var definition) || definition.ValueKind != JsonValueKind.Object) continue;
                var id = PropText(definition, "id");
                if (id.Length == 0) continue;
                actor.Statuses[id] = new KitStatus { Id = id, SourceId = actor.Id, AbilityId = ability.Id, Definition = definition,
                    StartedAt = Tick, ExpiresAt = Tick + Seconds(Prop(definition, "seconds")), Stacks = 1, NextTickAt = Tick + 3 * TicksPerSecond };
                Emit("status-applied", actor.Id, actor.Id, ability.Id, (int)Prop(definition, "seconds"), SourceAction(ability), instance, id);
            }
        if (rules.TryGetProperty("manaRestoreFraction", out var mana) && mana.TryGetProperty(ability.Id, out var fraction) &&
            fraction.ValueKind == JsonValueKind.Number && fraction.GetDouble() > 0)
            actor.Mana = Math.Min(actor.MaxMana, actor.Mana + (int)Math.Round(actor.MaxMana * fraction.GetDouble()));
    }

    /// <summary>H3 (SpecTarget): a utility whose applyStatus targets the enemy is aimed at the enemy when the kit opts in.</summary>
    private bool E28StatusTargetsEnemy(ActorState actor, AbilityDefinition ability) =>
        E28Rules(actor) is { } rules && rules.TryGetProperty("utilityStatusTargetsEnemy", out var on) && on.ValueKind == JsonValueKind.True &&
        StatusDefinitions(ability, "applyStatus").Any(d => PropText(d, "target") == "target");
}
