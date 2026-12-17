using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.Combat;

internal static class Gameplay
{
    public static double Number(AbilityDefinition ability, string key, double fallback = 0) =>
        ability.Gameplay.ValueKind == JsonValueKind.Object && ability.Gameplay.TryGetProperty(key, out var value)
            && value.ValueKind == JsonValueKind.Number && value.TryGetDouble(out var number) ? number : fallback;

    public static bool Flag(AbilityDefinition ability, string key) =>
        ability.Gameplay.ValueKind == JsonValueKind.Object && ability.Gameplay.TryGetProperty(key, out var value)
            && value.ValueKind == JsonValueKind.True;

    public static double AtLevel(AbilityDefinition ability, string key, int level, double fallback = 0)
    {
        if (ability.Gameplay.ValueKind != JsonValueKind.Object || !ability.Gameplay.TryGetProperty(key, out var map) ||
            map.ValueKind != JsonValueKind.Object) return fallback;
        var threshold = -1;
        foreach (var property in map.EnumerateObject())
            if (int.TryParse(property.Name, out var entryLevel) && entryLevel <= level && entryLevel > threshold &&
                property.Value.ValueKind == JsonValueKind.Number && property.Value.TryGetDouble(out var amount))
            { threshold = entryLevel; fallback = amount; }
        return fallback;
    }

    public static string Text(AbilityDefinition ability, string key, string fallback = "") =>
        ability.Gameplay.ValueKind == JsonValueKind.Object && ability.Gameplay.TryGetProperty(key, out var value)
            && value.ValueKind == JsonValueKind.String ? value.GetString() ?? fallback : fallback;

    public static string Element(AbilityDefinition ability) => Text(ability, "element",
        ability.Tags.Contains("fire") ? "fire" : ability.Tags.Contains("ice") ? "ice" :
        ability.Tags.Contains("thunder") ? "thunder" : "unaspected");

    public static bool IsAttack(AbilityDefinition ability) => Number(ability, "potency") > 0 ||
        ability.JobIds is ["SGE"] && Flag(ability, "dotOnly") && OptionalJobCatalog.TryGameplayKey(ability, "dotOnly", out _);
    public static bool IsHeal(AbilityDefinition ability) => Number(ability, "healPotency") > 0;
    public static bool UsesSharedRecast(AbilityDefinition ability) =>
        Number(ability,"arrowChargeGroup")==0 && (IsAttack(ability) || IsHeal(ability) || IsTransition(ability) || Flag(ability, "useOutsideCombat") ||
            IsDancerStep(ability) || IsCanvasCast(ability));

    internal static bool IsDancerStep(AbilityDefinition ability) => ability.JobIds is ["DNC"] &&
        OptionalJobCatalog.TryGameplayKey(ability, "dancer", out _) && ability.Gameplay.TryGetProperty("dancer", out var data) &&
        data.ValueKind == JsonValueKind.Object && data.TryGetProperty("gcdUtility", out var utility) && utility.ValueKind == JsonValueKind.True;

    internal static bool IsCanvasCast(AbilityDefinition ability) => ability.JobIds is ["PCT"] &&
        Flag(ability, "pctCastUtility") && OptionalJobCatalog.TryGameplayKey(ability, "pctCastUtility", out _);
    public static bool IsTransition(AbilityDefinition ability) => ability.Category == AbilityCategory.Innate &&
        (Number(ability, "grantsAstralFire") > 0 || Number(ability, "grantsUmbralIce") > 0);

    /// <summary>
    /// An ability is usable when every gameplay key it carries has an engine handler (see <see cref="GameplayKeys"/>) and at
    /// least one behaviour key is set. The catalog refuses to load unknown keys, so this is a per-ability capability filter.
    /// </summary>
    public static bool Supported(AbilityDefinition ability)
    {
        if (ability.Gameplay.ValueKind != JsonValueKind.Object) return false;
        var behaviour = IsAttack(ability) || IsHeal(ability) || IsTransition(ability);
        foreach (var property in ability.Gameplay.EnumerateObject())
        {
            if (!OptionalJobCatalog.TryGameplayKey(ability, property.Name, out var kind)) return false;
            if (kind == GameplayKeys.Kind.Behaviour && Truthy(property.Name, property.Value)) behaviour = true;
        }
        return behaviour;
    }

    private static bool Truthy(string key, JsonElement value) => value.ValueKind switch
    {
        JsonValueKind.True or JsonValueKind.Object or JsonValueKind.Array => true,
        JsonValueKind.String => value.GetString() is { Length: > 0 },
        // Multipliers act only in their meaningful direction (the pre-registry whitelist used the same thresholds).
        JsonValueKind.Number => key switch
        {
            "stanceEnmityMultiplier" or "songDamageMultiplier" or "outgoingDamageMultiplier" => value.GetDouble() > 1,
            "hasteMultiplier" => value.GetDouble() is > 0 and < 1,
            _ => value.GetDouble() > 0
        },
        _ => false
    };
}
