using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace Reimagined.Runs;

public sealed record ArtisanAction(int Id, int Level, int QuestRequirement);
public sealed record ArtisanClass(JobDefinition Job, int? CraftType, int GuildQuest, int IntroQuest,
    int Issuer, int Receiver, int ToolItem, IReadOnlyList<ArtisanAction> Actions);

/// <summary>The supplied stage-one jobs have their own noncombat catalogue. They cannot enter a
/// build, a battle party, a class-creation menu or a rotation by appearing here.</summary>
public sealed partial class ArtisanCatalog
{
    private const string SourceHash = "DB97E4FAC61E3D7CE91A312E1EBA2E2346948C3C777A8AB32BFCB9BBEAE2575C";
    private readonly Dictionary<string, ArtisanClass> classes = new(StringComparer.Ordinal);
    private readonly Dictionary<int, (ArtisanClass Class, QuestDef Quest)> introductions = [];
    public IReadOnlyCollection<ArtisanClass> Classes => classes.Values;
    public ArtisanClass? Find(string job) => classes.GetValueOrDefault(job);
    private static readonly HashSet<string> classIds = QuestCatalog.DohClasses.Select(c => c.Abbr).ToHashSet(StringComparer.Ordinal);
    public static bool IsClass(string id) => classIds.Contains(id);

    private ArtisanCatalog() { }

    internal static ArtisanCatalog Load(string projectRoot, ItemCatalog items)
    {
        var text = File.ReadAllText(Path.Combine(projectRoot, "data/original-client/systems/doh-stage1/stage1.json"))
            .ReplaceLineEndings("\n");
        // Approve the combined source only, including the 22 quest keys and the amounts paid.
        if (Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(text))) != SourceHash)
            throw new InvalidDataException("Artisan stage-one source changed. Recheck the class and reward bindings.");
        using var doc = JsonDocument.Parse(text);
        var root = doc.RootElement;
        var result = new ArtisanCatalog();
        var questRows = root.GetProperty("quests").EnumerateArray().ToArray();
        var rows = root.GetProperty("classes").EnumerateArray().ToDictionary(c => c.GetProperty("abbr").GetString()!);
        foreach (var (abbr, source, name) in QuestCatalog.DohClasses)
        {
            var row = rows[abbr];
            var role = row.GetProperty("role").GetString()!;
            int? craftType = row.GetProperty("craftType") is { ValueKind: JsonValueKind.Number } ct ? ct.GetInt32() : null;
            if (row.GetProperty("classJob").GetInt32() != source || row.GetProperty("name").GetString() != name ||
                role != (source <= 15 ? "crafter" : "gatherer") || craftType != (source <= 15 ? source - 8 : (int?)null) ||
                !QuestCatalog.ClassJobIds.TryGetValue(abbr, out var registered) || registered != source ||
                !QuestRules.CategoryJobs.TryGetValue(name, out var jobs) || !jobs.SequenceEqual([abbr]))
                throw new InvalidDataException($"Artisan class mismatch: {abbr}");
            JsonElement One(string kind) => questRows.Single(q => q.GetProperty("class").GetString() == abbr &&
                q.GetProperty("kind").GetString() == kind);
            var guild = One("guild-join");
            var intro = One("talk");
            var guildId = guild.GetProperty("quest").GetInt32();
            var introId = intro.GetProperty("quest").GetInt32();
            var issuer = guild.GetProperty("issuer").GetInt32();
            var receiver = intro.GetProperty("target").GetInt32();
            if (intro.GetProperty("issuer").GetInt32() != issuer || intro.GetProperty("classJobParam").GetInt32() != source ||
                intro.GetProperty("previous").EnumerateArray().Single().GetInt32() != guildId)
                throw new InvalidDataException($"Artisan introduction mismatch: {abbr}");
            var reward = intro.GetProperty("reward");
            var grants = reward.GetProperty("items").EnumerateArray().Select(g =>
                new QuestRewardItemDef(g.GetProperty("itemId").GetInt32(), g.GetProperty("count").GetInt32())).ToArray();
            if (grants.Any(g => items.Find(g.ItemId) is null || g.Count <= 0) ||
                items.Find(grants[0].ItemId) is not { Slots: [0], LevelEquip: 1 } tool || !items.UsableBy(tool, abbr) ||
                QuestCatalog.ClassJobIds.Keys.Any(job => job != abbr && items.UsableBy(tool, job)))
                throw new InvalidDataException($"Unverified artisan reward: {abbr}");
            var actions = craftType.HasValue
                ? root.GetProperty("craftActions").EnumerateArray().Select(a => new ArtisanAction(
                    a.GetProperty("perClass").GetProperty(abbr).GetInt32(), a.GetProperty("level").GetInt32(),
                    a.GetProperty("questRequirement").GetInt32())).ToArray()
                : root.GetProperty("gatherActions").EnumerateArray().Where(a => a.GetProperty("classJob").GetInt32() == source)
                    .Select(a => new ArtisanAction(a.GetProperty("action").GetInt32(), a.GetProperty("level").GetInt32(), 0)).ToArray();
            var job = new JobDefinition { Id = abbr, Name = name, SourceClassJobId = source, PartyRole = role,
                ProgressionTrackId = abbr, IsArtisan = true, RequiredUnlocks = ["artisan-enrollment"] };
            var artisan = new ArtisanClass(job, craftType, guildId, introId, issuer, receiver, tool.Id, Array.AsReadOnly(actions));
            result.classes.Add(abbr, artisan);
            result.introductions.Add(guildId, (artisan, new QuestDef(guildId, guild.GetProperty("name").GetString()!,
                1, guild.GetProperty("classJobCategory").GetProperty("name").GetString()!, 0, [], "all", issuer, issuer,
                [new QuestStepDef(0, "guild-join-dialogue", [issuer], [])], new QuestRewardDef(0, 0, [], []))
                { IsTrial = true, Capabilities = ["guild-join"] }));
            result.introductions.Add(introId, (artisan, new QuestDef(introId, intro.GetProperty("name").GetString()!,
                1, intro.GetProperty("classJobCategory").GetProperty("name").GetString()!, 0, [guildId], "all", issuer, receiver,
                [new QuestStepDef(0, "accept", [issuer], []), new QuestStepDef(255, "report", [receiver], [])],
                new QuestRewardDef(reward.GetProperty("gil").GetInt32(), reward.GetProperty("expFactor").GetInt32(), grants, []))
                { IsTrial = true }));
        }
        if (HandInsEnabled) result.LoadHandIns(questRows, items);
        return result;
    }

    internal void Validate(SkillCatalog combat)
    {
        if (combat.Jobs.Any(job => job.IsArtisan || classes.ContainsKey(job.Id) || job.SourceClassJobId is >= 8 and <= 18 ||
                job.BaseJobId is { } parent && classes.ContainsKey(parent) ||
                job.ProgressionTrackId is { } track && classes.ContainsKey(track)) ||
            combat.Abilities.Any(ability => ability.JobIds.Any(classes.ContainsKey)) ||
            combat.Builds.Any(build => build.JobIds.Any(classes.ContainsKey)))
            throw new InvalidDataException("A noncombat class cannot be registered as a combat class.");
    }

    internal (ArtisanClass Class, QuestDef Quest)? Introduction(int id) =>
        introductions.TryGetValue(id, out var pair) ? pair : null;

    /// <summary>Explicit, opt-in trial attachment only. An unrelated definition with a matching ID
    /// is a collision, never a way to enroll a class.</summary>
    public QuestCatalog WithIntroductions(QuestCatalog quests)
    {
        if (!QuestCatalog.DohEnabled) throw new InvalidOperationException("doh-disabled");
        foreach (var (_, q) in introductions.Values) quests = quests.WithIsolatedTrial(q);
        return quests;
    }
}
