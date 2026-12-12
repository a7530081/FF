using System.Text.Json;

namespace Reimagined.Runs;

/// <summary>
/// E28 kit-PLD: an action the original replaces at a level (trait 260 戰女神之怒 -> 王權劍, 412 盾陣 -> 聖盾陣, 415 深奧之靈 -> 償贖劍, 564 預警 -> 極致防禦,
/// 565 安魂祈禱 -> 絕對統治) is no longer owned from that level. The ability carries <c>"e28": { "supersededAtLevel": N }</c> as extension data.
/// Generic: any job's data may use it. One hook in RunService.PermanentlyEligible calls <see cref="IsSuperseded"/>.
/// </summary>
public static class SupersededAbilities
{
    public static bool IsSuperseded(AbilityDefinition ability, int level) =>
        ability.AdditionalData is { } extra && extra.TryGetValue("e28", out var e28) && e28.ValueKind == JsonValueKind.Object &&
        e28.TryGetProperty("supersededAtLevel", out var at) && at.ValueKind == JsonValueKind.Number && at.GetInt32() <= level;
}
