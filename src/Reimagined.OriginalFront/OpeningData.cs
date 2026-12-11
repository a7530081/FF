using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

/// <summary>
/// E26-opening (switch OF_OPENING=1, default off): one starting city's opening territory from
/// data/original-client/opening/territories.json (tools/original-client/opening/build_opening_territories.py).
/// OpeningTerritory = the TerritoryType with intended use 6 of the city's bg pack (181 / 182 / 183), CityTerritory = the served city
/// TerritoryType of the same pack (128 / 130 / 132). Start = where a new career is placed (label INFERRED: the Level row of the
/// Opening define POS_SEQ_1_CLOSED_RETURN_1; the true first-login spawn is not in the data), facing the first-quest NPC
/// (implementation_choice).
/// </summary>
public sealed record OpeningTown(string City, string Bg, int OpeningTerritory, int CityTerritory, double X, double Y, double Z, double Facing, string Source);

public static class OpeningData
{
    public const string RelativePath = "data/original-client/opening/territories.json";
    public const string Switch = "OF_OPENING";

    /// <summary>The switch as the environment has it now (read per host instance, never cached in a static).</summary>
    public static bool SwitchOn => Environment.GetEnvironmentVariable(Switch) == "1";

    /// <summary>Every town of the data file; empty when the file is missing or unreadable (the reason goes to <paramref name="issues"/>).</summary>
    public static IReadOnlyList<OpeningTown> Load(string projectRoot, List<string>? issues = null)
    {
        var path = Path.Combine(projectRoot, RelativePath);
        if (!File.Exists(path)) { issues?.Add($"{RelativePath} missing (run tools/original-client/opening/build_opening_territories.py)"); return []; }
        try
        {
            using var doc = JsonDocument.Parse(File.ReadAllBytes(path));
            var towns = new List<OpeningTown>();
            foreach (var t in doc.RootElement.GetProperty("towns").EnumerateArray())
            {
                var start = t.GetProperty("start");
                var p = start.GetProperty("position").EnumerateArray().Select(v => v.GetDouble()).ToArray();
                if (p.Length != 3 || p.Any(v => !double.IsFinite(v))) throw new InvalidDataException("start.position is not three finite numbers");
                towns.Add(new OpeningTown(t.GetProperty("city").GetString() ?? "", t.GetProperty("bg").GetString() ?? "", t.GetProperty("openingTerritory").GetInt32(),
                    t.GetProperty("cityTerritory").GetInt32(), p[0], p[1], p[2], start.GetProperty("facing").GetDouble(), start.GetProperty("source").GetString() ?? ""));
            }
            return towns;
        }
        catch (Exception e) when (e is JsonException or KeyNotFoundException or InvalidOperationException or InvalidDataException or FormatException)
        { issues?.Add($"{RelativePath}: {e.Message}"); return []; }
    }
}

/// <summary>
/// E26-opening rule opening-exit-on-accept-v1 (implementation_choice, derived from quest data, no quest id in code): a quest accepted
/// in an opening territory whose issuer stands in that territory and whose receiver stands in the city of the same bg pack is the
/// quest that takes the character out of the opening (the second main quest of each city: issuer 莫莫蒂 1003988 @182 / receiver
/// 莫莫蒂 1001353 @130, 繆恩 1001140 @183 / 1000100 @132, 巴德龍 1002697 @181 / 1000972 @128; client-sheet Level rows in
/// playable.json). Evidence for "on accept": every later step of those quests is outside the opening territory (131 / 133 / 129
/// and the city), and the reference accept scenes end in a FadeOut with no FadeIn (data/story/scenes; work/e26/review/result.json).
/// </summary>
public static class OpeningRules
{
    /// <summary>The city territory the character moves to when <paramref name="quest"/> is accepted in <paramref name="here"/>; null: no move.</summary>
    public static int? ExitCity(QuestDef quest, int here, IReadOnlyDictionary<int, int> openingCities) =>
        openingCities.TryGetValue(here, out var city) && quest.IssuerTerritory == here && quest.ReceiverTerritory == city ? city : null;
}
