using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace Reimagined.Runs;

public sealed partial class Career
{
    [JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)]
    public ClientAchievementState? ClientAchievements { get; set; }
}

// Only primary facts are stored. Titles, item candidates and points are projections of the pinned table.
// A revision is opaque and changes on every title choice or grant, not on every count increment.
public sealed class ClientAchievementState
{
    public int Defeats { get; set; }
    public SortedSet<int> Earned { get; set; } = [];
    public int? Title { get; set; }
    public string Revision { get; set; } = Guid.NewGuid().ToString("N");
}

public sealed record AchievementItemCandidate(int Achievement, int Item);
public sealed record AchievementView(int Defeats, int[] Earned, int Points, int[] Titles, int? Title,
    string? Revision, AchievementItemCandidate[] Pending);

/// <summary>Indexed projection of the supplied E27 AchievementBook. No free-form counters or target IDs.</summary>
internal sealed class AchievementRules
{
    private const string TableHash = "004BEEEAC3C591E409B0E2BA20543A16AAF29A5C5E618180015381379B29405A";
    private sealed record Row(int Id, int Points, int Title, int Item, int[] Needs);
    private readonly Dictionary<int, Row> rows = [];
    private readonly Dictionary<int, List<int>> quests = [];
    private readonly Dictionary<(int ClassJob, int Level), int> levels = [];
    private readonly Dictionary<int, int> defeats = [];
    private readonly Dictionary<int, List<int>> dependents = [];

    private static void Index(Dictionary<int, List<int>> index, int key, int id)
    {
        if (!index.TryGetValue(key, out var hits)) index.Add(key, hits = []);
        hits.Add(id);
    }

    internal AchievementRules(string project)
    {
        string path = Path.Combine(project, "data/original-client/e27-sys-achievements/achievements.json");
        var text = File.ReadAllText(path).ReplaceLineEndings("\n");
        if (Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(text))) != TableHash)
            throw new InvalidDataException("Achievement bindings changed; verify links before enabling.");
        using var doc = JsonDocument.Parse(text);
        foreach (var entry in doc.RootElement.GetProperty("achievements").EnumerateArray())
        {
            var rule = entry.GetProperty("rule");
            if (rule.ValueKind != JsonValueKind.Object || !rule.GetProperty("armed").GetBoolean()) continue;
            int id = entry.GetProperty("id").GetInt32();
            int[] needs = [];
            int Key(string key) => rule.GetProperty(key).GetInt32();
            switch (rule.GetProperty("rule").GetString())
            {
                case "quest-complete":
                    Index(quests, Key("quest"), id);
                    break;
                case "quest-any":
                    foreach (var q in rule.GetProperty("quests").EnumerateArray()) Index(quests, q.GetInt32(), id);
                    break;
                case "classjob-level":
                    levels.Add((Key("classJob"), Key("level")), id);
                    break;
                case "counter" when Key("counter") == 11 && rule.GetProperty("event").GetString() == "kill":
                    defeats.Add(Key("threshold"), id);
                    break;
                case "all-achievements":
                    needs = rule.GetProperty("achievements").EnumerateArray().Select(a => a.GetInt32()).ToArray();
                    if (needs.Length == 0) throw new InvalidDataException("Empty achievement prerequisites.");
                    foreach (int need in needs) Index(dependents, need, id);
                    break;
                // CFC 84 has no confirmed, non-test completion source in this route.
                case "duty-clear": continue;
                default: throw new InvalidDataException("Unknown active achievement condition.");
            }
            rows.Add(id, new(id, entry.GetProperty("points").GetInt32(), entry.GetProperty("titleId").GetInt32(),
                entry.GetProperty("item").GetInt32(), needs));
        }
        if (rows.Count != 707 || levels.Count != 262 || defeats.Count != 8)
            throw new InvalidDataException("Incomplete achievement index.");
    }

    private bool OwnsTitle(ClientAchievementState s, int title) =>
        title > 0 && s.Earned.Any(id => rows[id].Title == title);

    private bool Valid(ClientAchievementState s) => s.Defeats >= 0 && Guid.TryParseExact(s.Revision, "N", out _)
        && s.Earned != null && s.Earned.All(id => rows.TryGetValue(id, out var row) && row.Needs.All(s.Earned.Contains))
        && (s.Title is null || OwnsTitle(s, s.Title.Value));

    private void Earn(Career career, int id)
    {
        var s = career.ClientAchievements ??= new();
        // A damaged optional ledger cannot abort a legitimate quest settlement or level-up.
        if (!Valid(s) || !s.Earned.Add(id)) return;
        s.Revision = Guid.NewGuid().ToString("N");
        if (dependents.TryGetValue(id, out var next))
            foreach (int candidate in next)
                if (rows[candidate].Needs.All(s.Earned.Contains)) Earn(career, candidate);
    }

    internal void Quest(Career career, int id)
    {
        if (quests.TryGetValue(id, out var candidates))
            foreach (int candidate in candidates) Earn(career, candidate);
    }

    internal void Level(Career career, int job, int level)
    {
        if (levels.TryGetValue((job, level), out int id)) Earn(career, id);
    }

    internal bool Defeat(Career career)
    {
        var s = career.ClientAchievements ??= new();
        if (!Valid(s) || s.Defeats == int.MaxValue) return false;
        if (defeats.TryGetValue(++s.Defeats, out int id)) Earn(career, id);
        return true;
    }

    internal AchievementView View(Career career, int? equip = null, string? revision = null)
    {
        var s = career.ClientAchievements;
        if (s != null && !Valid(s)) throw new RuleException("invalid-achievement-state", "Invalid achievement ledger.");
        if (equip is int title)
        {
            if (s == null || revision != s.Revision) throw new RuleException("stale-title", "Request the current title list.");
            if (title != 0 && !OwnsTitle(s, title)) throw new RuleException("unearned-title", "Unavailable title.");
            s.Title = title == 0 ? null : title;
            s.Revision = Guid.NewGuid().ToString("N");
        }
        if (s == null) return new(0, [], 0, [], null, null, []);
        var earned = s.Earned.Select(a => rows[a]).ToArray();
        return new(s.Defeats, s.Earned.ToArray(), earned.Sum(a => a.Points),
            earned.Where(a => a.Title > 0).Select(a => a.Title).Distinct().Order().ToArray(), s.Title, s.Revision,
            earned.Where(a => a.Item > 0).Select(a => new AchievementItemCandidate(a.Id, a.Item)).ToArray());
    }
}

public sealed partial class RunService
{
    public const string AchievementSwitch = "OF_E27_ACHIEVEMENTS";
    private AchievementRules? achievementRules;

    public bool AttachAchievementActivity(string project)
    {
        achievementRules = null;
        if (Environment.GetEnvironmentVariable(AchievementSwitch) != "1") return false;
        achievementRules = new(project);
        return true;
    }

    // Called in the accepted settlement transaction. QuestGrant never visits this hook.
    private void EarnQuestAchievements(Career career, int questId)
    {
        if (achievementRules != null && !IsCompanion(career) && career.ClientQuests?.Completed.Contains(questId) == true)
            achievementRules.Quest(career, questId);
    }

    // Keep the original experience logic. Only the selected field and quest paths may earn levels;
    // previous levels, study tracks, grant/setlevel commands and old data are never scanned for credit.
    private void AddEarnedExperienceToTrack(Career career, string track, long amount)
    {
        var rules = achievementRules;
        if (rules == null || IsCompanion(career))
        {
            AddExperienceToTrack(career, track, amount);
            return;
        }
        var before = career.Progress.GetValueOrDefault(track)?.Level ?? 1;
        AddExperienceToTrack(career, track, amount);
        if (before < 1 || before >= career.Progress[track].Level) return;
        var job = catalog.Jobs.Find(j => j.Id == track) ?? catalog.Artisans?.Find(track)?.Job;
        if (job is not { SourceClassJobId: > 0 } || !career.UnlockedJobs.Contains(career.SelectedJobId) ||
            catalog.ProgressionTrack(career.SelectedJobId) != track) return;
        for (var level = before + 1; level <= career.Progress[track].Level; ++level)
            rules.Level(career, job.SourceClassJobId, level);
    }

    public AchievementView AchievementSnapshot(Operation op) =>
        store.Read(state => Achievements().View(Own(state, op)));

    public AchievementView EquipAchievementTitle(Operation op, int title, string revision) =>
        store.Mutate(op, new { kind = "achievement-title", op.CharacterId, title, revision },
            state => Achievements().View(Own(state, op), title, revision));

    // Server-only. One credit per verified, deduplicated activity callback, never an operation in a message.
    public bool RecordAchievementDefeat(Operation op, string? fieldRun) =>
        store.UpdateUntracked(op.CharacterId, state =>
        {
            var career = Own(state, op);
            if (IsCompanion(career) || string.IsNullOrWhiteSpace(fieldRun) || fieldRun != career.ActiveRunId ||
                !state.Runs.TryGetValue(fieldRun, out var run) || run.CharacterId != career.CharacterId ||
                run.Mode != RunMode.Field || run.Phase != RunPhase.Active) return false;
            return Achievements().Defeat(career);
        });

    private AchievementRules Achievements() => achievementRules ?? throw Error("achievements-disabled");
}
