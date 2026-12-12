using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.Combat;

/// <summary>
/// E28 kit-PLD rules the generic keys cannot express. The data sits on the ability as extension object <c>"e28"</c> (outside
/// <c>gameplay</c>, so no <see cref="GameplayKeys"/> entry is needed); no ability id appears in code:
/// <list type="bullet">
/// <item><c>instantWithStatus</c> [status ids]: the cast is instant while one of the statuses is active (神聖魔法效果提高, 安魂祈禱).</item>
/// <item><c>statusPotency</c> [{status, potencyByLevel}] in priority order: the first active status replaces the potency
/// (sheet: 神聖魔法效果提高與安魂祈禱狀態並存時，優先適用神聖魔法效果提高). On an ability with <c>instantWithStatus</c> that same status
/// loses one stack when the attack resolves.</item>
/// <item><c>consumeStacks</c> [status ids]: one stack of each is spent when the attack resolves (悔罪 and the three blades spend 安魂祈禱).</item>
/// <item><c>manaMultiplierFromLevel</c> {level: factor}: MP cost factor from a level (trait 207: -50% from Lv64).</item>
/// <item><c>restoreMana</c> [{fromLevel, fractionOfMax, comboOnly}] and <c>healSelf</c> [{fromLevel, potency}] after the attack resolved.</item>
/// </list>
/// Hooks (HOOKS.md): Planning.cs NaturallyInstant, Casting.cs ManaCost / potency / after AfterAttackResolved. Without the hooks this file
/// changes nothing.
/// </summary>
internal static class PaladinKit
{
    private static JsonElement? E28(AbilityDefinition ability) =>
        ability.AdditionalData is { } extra && extra.TryGetValue("e28", out var e) && e.ValueKind == JsonValueKind.Object ? e : null;

    private static bool Active(ActorState actor, string id, long tick) =>
        actor.Statuses.TryGetValue(id, out var s) && s.ExpiresAt > tick && s.Stacks > 0;

    private static double AtLevel(JsonElement map, int level, double fallback)
    {
        var best = -1;
        foreach (var p in map.EnumerateObject())
            if (int.TryParse(p.Name, out var l) && l <= level && l > best && p.Value.ValueKind == JsonValueKind.Number) { best = l; fallback = p.Value.GetDouble(); }
        return fallback;
    }

    /// <summary>Planning.cs NaturallyInstant hook.</summary>
    public static bool InstantWithStatus(ActorState actor, AbilityDefinition ability, long tick)
    {
        if (E28(ability) is not { } e || !e.TryGetProperty("instantWithStatus", out var list) || list.ValueKind != JsonValueKind.Array) return false;
        foreach (var id in list.EnumerateArray()) if (id.ValueKind == JsonValueKind.String && Active(actor, id.GetString()!, tick)) return true;
        return false;
    }

    /// <summary>Casting.cs ManaCost hook: <paramref name="cost"/> is the flat sheet cost.</summary>
    public static double ManaCostAt(ActorState actor, AbilityDefinition ability, double cost)
    {
        if (cost <= 0 || E28(ability) is not { } e || !e.TryGetProperty("manaMultiplierFromLevel", out var map) || map.ValueKind != JsonValueKind.Object) return cost;
        return cost * AtLevel(map, actor.PermanentLevel, 1);
    }

    /// <summary>The first active status of <c>statusPotency</c> with its potency at the actor's level, or null.</summary>
    public static (string Status, double Potency)? Matching(ActorState actor, AbilityDefinition ability, long tick)
    {
        if (E28(ability) is not { } e || !e.TryGetProperty("statusPotency", out var list) || list.ValueKind != JsonValueKind.Array) return null;
        foreach (var entry in list.EnumerateArray())
        {
            var id = entry.GetProperty("status").GetString()!;
            if (!Active(actor, id, tick)) continue;
            var p = AtLevel(entry.GetProperty("potencyByLevel"), actor.PermanentLevel, 0);
            if (p > 0) return (id, p);
        }
        return null;
    }

    /// <summary>Casting.cs potency hook.</summary>
    public static double StatusPotency(ActorState actor, AbilityDefinition ability, double potency, long tick) =>
        Matching(actor, ability, tick) is { } m ? m.Potency : potency;

    public static IEnumerable<JsonElement> List(AbilityDefinition ability, string key)
    {
        if (E28(ability) is { } e && e.TryGetProperty(key, out var list) && list.ValueKind == JsonValueKind.Array)
            foreach (var item in list.EnumerateArray()) yield return item;
    }

    public static bool Instant(AbilityDefinition ability) => E28(ability) is { } e && e.TryGetProperty("instantWithStatus", out _);
}

public sealed partial class CombatWorld
{
    /// <summary>
    /// Casting.cs hook after <c>AfterAttackResolved</c>: spends the status the potency was taken from (神聖魔法效果提高 before 安魂祈禱), the
    /// <c>consumeStacks</c> stacks, restores MP and heals the wielder. <paramref name="statusAtResolve"/> is read before the attack's own statuses are
    /// applied, so the caller passes the snapshot taken by <see cref="PldStatusSnapshot"/> at the potency hook.
    /// </summary>
    private void PldAfterResolve(ActorState actor, AbilityDefinition ability, bool comboMet, string instance, string? matchedStatus)
    {
        if (PaladinKit.Instant(ability) && matchedStatus is { } id) PldSpend(actor, id);
        foreach (var item in PaladinKit.List(ability, "consumeStacks"))
            if (item.ValueKind == JsonValueKind.String) PldSpend(actor, item.GetString()!);
        foreach (var r in PaladinKit.List(ability, "restoreMana"))
        {
            if (actor.PermanentLevel < r.GetProperty("fromLevel").GetInt32()) continue;
            if (r.TryGetProperty("comboOnly", out var c) && c.ValueKind == JsonValueKind.True && !comboMet) continue;
            var gained = Math.Min(actor.MaxMana - actor.Mana, (int)Math.Round(actor.MaxMana * r.GetProperty("fractionOfMax").GetDouble()));
            if (gained <= 0) continue;
            actor.Mana += gained;
            Emit("resource-gained", actor.Id, null, ability.Id, gained, SourceAction(ability), instance, "mana");
        }
        foreach (var h in PaladinKit.List(ability, "healSelf"))
        {
            if (actor.PermanentLevel < h.GetProperty("fromLevel").GetInt32()) continue;
            var restored = RestoreHealth(actor, actor, (int)Math.Round(h.GetProperty("potency").GetDouble() * actor.WeaponMultiplier));
            if (restored > 0) Emit("healed", actor.Id, actor.Id, ability.Id, restored, SourceAction(ability), instance, "self-heal");
        }
    }

    private void PldSpend(ActorState actor, string statusId)
    {
        if (!actor.Statuses.TryGetValue(statusId, out var s) || s.ExpiresAt <= Tick) return;
        if (--s.Stacks <= 0) actor.Statuses.Remove(statusId);
    }

    /// <summary>The status that <see cref="PaladinKit.StatusPotency"/> used for this cast, or null.</summary>
    private string? PldStatusSnapshot(ActorState actor, AbilityDefinition ability) => PaladinKit.Matching(actor, ability, Tick)?.Status;
}
