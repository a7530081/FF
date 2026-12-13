using System.Text.Json;

namespace Reimagined.Runs;

/// <summary>
/// E26-intro (switch OF_QUEST_INTRO=1, default off): one row of data/original-client/quests/intro-tour.json
/// (work/e26/tools/build_intro_tour.py), a 冒險者入門 variant. Its seq 1 has three ToDos, each with its own 4-bit counter
/// (MEASURED-static: the quest's IsAcceptEvent / GetTodoArgs), and one event item whose count the client reads from
/// <see cref="ItemCounter"/> at seq 1 (GetEventItems). Engineering model only; nothing here was accepted by the client.
/// </summary>
public sealed record IntroTourQuest(int QuestId, string City, int AetheryteId, string AetheryteCounter, int GuildNpc, string GuildCounter,
    int MerchantNpc, string MerchantCounter, int EventItemId, string ItemCounter)
{
    public IEnumerable<string> TodoCounters => [AetheryteCounter, GuildCounter, MerchantCounter];
}

public sealed class IntroTourTable
{
    public const string ArcanistPath = "data/original-client/quests/e27-gap-data-2/65645.json";
    public const string RelativePath = "data/original-client/quests/intro-tour.json";
    public const string Switch = "OF_QUEST_INTRO";

    /// <summary>The switch as the environment has it now. Read once per host instance (Bridge field), never cached in a static.</summary>
    public static bool SwitchOn => Environment.GetEnvironmentVariable(Switch) == "1";

    private readonly Dictionary<int, IntroTourQuest> quests;
    public IReadOnlyDictionary<int, IntroTourQuest> Quests => quests;
    public IntroTourTable(IEnumerable<IntroTourQuest> rows) { quests = rows.ToDictionary(r => r.QuestId); }
    public IntroTourQuest? Find(int questId) => quests.GetValueOrDefault(questId);

    /// <summary>Every row of the data file; an empty table when the file is missing or unreadable (the reason goes to <paramref name="issues"/>).</summary>
    public static IntroTourTable Load(string projectRoot, List<string>? issues = null, bool acnTrial = false)
    {
        var path = Path.Combine(projectRoot, RelativePath);
        if (!File.Exists(path)) { issues?.Add($"{RelativePath} missing (run work/e26/tools/build_intro_tour.py)"); return new IntroTourTable([]); }
        try
        {
            using var doc = JsonDocument.Parse(File.ReadAllBytes(path));
            var rows = new List<IntroTourQuest>();
            void Add(JsonElement q)
            {
                string S(string a, string b) => q.GetProperty(a).GetProperty(b).GetString() ?? throw new InvalidDataException($"{a}.{b}");
                int I(string a, string b) => q.GetProperty(a).GetProperty(b).GetInt32();
                var row = new IntroTourQuest(q.GetProperty("questId").GetInt32(), q.GetProperty("city").GetString() ?? "", I("aetheryte", "aetheryteId"), S("aetheryte", "counter"),
                    I("guild", "enpcBaseId"), S("guild", "counter"), I("merchant", "enpcBaseId"), S("merchant", "counter"), I("item", "eventItemId"), S("item", "counter"));
                var names = row.TodoCounters.Append(row.ItemCounter).ToList();
                if (names.Distinct().Count() != 4 || names.Any(n => Array.IndexOf(QuestCatalog.CounterNames, n) < 0))
                    throw new InvalidDataException($"quest {row.QuestId}: counters {string.Join(",", names)} are not four distinct UI8 names");
                rows.Add(row);
            }
            foreach (var q in doc.RootElement.GetProperty("quests").EnumerateArray()) Add(q);
            if (acnTrial && rows.All(r => r.QuestId != 65645))
            {
                try
                {
                    using var bundle = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(projectRoot, ArcanistPath)));
                    var row = bundle.RootElement.GetProperty("introTourRow");
                    if (row.GetProperty("questId").GetInt32() != 65645 || row.GetProperty("startClassJobId").GetInt32() != 26
                        || row.GetProperty("city").GetString() != "limsa" || row.GetProperty("scenes").GetProperty("report").GetInt32() != 7)
                        throw new InvalidDataException("unexpected Arcanist tour");
                    Add(row);
                }
                catch (Exception e) when (e is IOException or JsonException or KeyNotFoundException or InvalidOperationException or InvalidDataException or FormatException)
                { issues?.Add($"{ArcanistPath}: {e.Message}"); }
            }
            return new IntroTourTable(rows);
        }
        catch (Exception e) when (e is JsonException or KeyNotFoundException or InvalidOperationException or InvalidDataException or FormatException or ArgumentException)
        { issues?.Add($"{RelativePath}: {e.Message}"); return new IntroTourTable([]); }
    }
}

/// <summary>E26-intro: the quest switches both ends print once at start, so the owner can see in each log what the session ran with and a
/// stale host build shows as a missing or different line (front: work/original-client-run/intro_tour.py QUEST_SWITCHES, same order).</summary>
public static class QuestSwitches
{
    public static readonly string[] Names = ["OF_QUEST_INTRO", "OF_OPENING", "OF_SCENES_NEW", "OF_QUEST_ALLOW_HANDOVER", "OF_QUEST_CUTSCENE_FLAGS", "OF_QUEST_TEST_AID",
        "OF_QUEST_LOCK_INTERIM", "OF_QUEST_EXP_V0", "OF_NO_QUESTS", "OF_EVENTS",
        // E28 quest-var-sync (QuestVars.Switches, same order)
        "OF_QUEST_VARS", "OF_QUEST_VARS_COMPLETE", "OF_QUEST_VARS_SEED", "OF_QUEST_VARS_ADVANCE", "OF_QUEST_VARS_RETALK",
        // E28 qb-entry-ct9003 (QuestBattlePrompt; the instance-mode switches it needs are printed by the STATION / QB lines)
        "OF_QB_PROMPT", "OF_QB_PROMPT_WIRE"];

    public static string Line(Func<string, string?>? env = null)
    {
        env ??= Environment.GetEnvironmentVariable;
        return "QUEST switches: " + string.Join(" ", Names.Select(n => $"{n}={(string.IsNullOrEmpty(env(n)) ? "-" : env(n))}"));
    }
}
