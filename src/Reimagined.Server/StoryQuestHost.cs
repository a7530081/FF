using System.Numerics;
using Reimagined.Runs;

namespace Reimagined.Server;

/// <summary>
/// Server side of the main scenario step runtime (Reimagined.Runs.StoryBook): binds quest Level placements to the served
/// territories, applies arrivals from the authoritative town/field positions, counts field kills and builds state.quests.
/// Single-threaded: the authority calls it under its gate.
/// </summary>
public sealed partial class StoryQuestHost
{
    public const int ArrivalTickInterval = 6; // 10 Hz arrival checks at the 60 Hz authority rate
    private readonly RunService runs;
    private readonly TownPresence town;
    private readonly FieldWorlds fields;
    private readonly TerritoryCatalog territories;
    public StoryBook Book { get; }
    public TimeSpan LoadTime { get; }
    public long Arrivals { get; private set; }
    public long KillsCounted { get; private set; }

    public StoryQuestHost(string projectRoot, TerritoryCatalog territories, FieldWorlds fields, TownPresence town, RunService runs)
    {
        this.runs = runs; this.town = town; this.fields = fields; this.territories = territories;
        var served = territories.Maps.Values.Concat(territories.FieldMaps.Values).GroupBy(m => m.TerritoryId).Select(g => g.First()).ToArray();
        // A source TerritoryType is served by the territory with the same scene, except quest-battle variants (intended use 9),
        // which are instances: their placements never map onto the open map.
        int? Serve(int territory, string? bg, int intendedUse)
        {
            if (served.Any(m => m.TerritoryId == territory)) return territory;
            if (bg is null || intendedUse == 9) return null;
            var name = bg[(bg.LastIndexOf('/') + 1)..];
            return served.Where(m => m.BgName == name).Select(m => (int?)m.TerritoryId).FirstOrDefault();
        }
        // Answered from the BNpcName sets read at catalog load (no field collision is loaded for this).
        bool FieldName(int territory, int bnpcNameId) => fields.Places(territory, bnpcNameId);
        var watch = System.Diagnostics.Stopwatch.StartNew();
        Book = StoryBook.Load(Path.Combine(projectRoot, "data/story/msq"), Serve, FieldName);
        LoadTime = watch.Elapsed;
        fields.KillListener = OnKill;
    }

    private static Operation Op(string owner, string characterId, string id) => new(id.Length <= 128 ? id : id[..128], owner, characterId);

    public bool TryPosition(string characterId, out int territory, out Vector3 feet) =>
        fields.TryPosition(characterId, out territory, out feet) || town.TryPosition(characterId, out territory, out feet);

    public void Tick(long tick)
    {
        this.tick = tick;
        TickBattles();
        if (tick % ArrivalTickInterval != 0) return;
        foreach (var (owner, id, territory, feet) in fields.Positions().Concat(town.Positions()).ToArray()) { Arrive(owner, id, territory, feet); Routing.Prewarm(territory, feet); }
        // Quest-layer enemies follow the current steps (quest-spawn-v1), checked at 1 Hz.
        if (tick % (ArrivalTickInterval * 10) == 0)
            foreach (var (owner, id, territory, _) in fields.Positions().ToArray())
            {
                try { fields.SetQuestSpawns(id, Book.QuestSpawns(runs.GetCharacter(owner, id).Career, territory)); }
                catch (RuleException) { }
            }
    }

    /// <summary>Apply the first pending arrival (parts complete one per check; a turn-in may chain the next quest).</summary>
    public bool Arrive(string owner, string characterId, int territory, Vector3 feet)
    {
        CharacterView profile;
        try { profile = runs.GetCharacter(owner, characterId); } catch (RuleException) { return false; }
        if (profile.Career.Story.Active.Count == 0) return false;
        var arrival = Book.Arrivals(profile.Career, territory, feet.X, feet.Y, feet.Z, npcParts: !profile.Career.Story.Interactive).FirstOrDefault();
        if (arrival is null) return false;
        try
        {
            runs.StoryArrive(Op(owner, characterId, $"story-{characterId}-{arrival.QuestId}-{arrival.Key}"), Book, arrival, territory, feet.X, feet.Y, feet.Z);
            Arrivals++;
            return true;
        }
        catch (RuleException) { return false; }
    }

    /// <param name="rewardKey">The field reward key of this kill (run id, visit nonce, monster, generation): unique per kill.</param>
    private void OnKill(string owner, string characterId, string rewardKey, FieldKillView kill)
    {
        var digest = Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(System.Text.Encoding.UTF8.GetBytes(rewardKey)))[..24];
        try
        {
            if (runs.StoryKill(Op(owner, characterId, $"story-kill-{characterId}-{digest}"), Book, kill.TerritoryId, kill.BNpcNameId) is not null)
                KillsCounted++;
        }
        catch (Exception error) when (error is RuleException or InvalidOperationException or KeyNotFoundException)
        {
            KillErrors++;
        }
    }
    public long KillErrors { get; private set; }

    public StoryStateView View(CharacterView profile)
    {
        var career = profile.Career;
        var level = runs.PermanentLevel(career, profile.Run?.JobId ?? career.SelectedJobId);
        return TryPosition(career.CharacterId, out var territory, out var feet)
            ? Book.View(career, level, territory, feet.X, feet.Y, feet.Z)
            : Book.View(career, level, null, 0, 0, 0);
    }

    /// <summary>story-* commands. Returns false for other kinds.</summary>
    public bool Command(Operation operation, string kind, System.Text.Json.JsonElement args, out object? result)
    {
        result = null;
        if (InteractionCommand(operation, kind, args, out result)) return true;
        if (!kind.StartsWith("story-", StringComparison.Ordinal)) return false;
        if (kind == "story-dialogue")
        {
            result = Book.Dialogue(args.OptionalId("questId") ?? throw new RuleException("missing-argument", "questId"));
            return true;
        }
        if (kind == "story-reward")
        {
            result = runs.StoryRewardChoice(operation, Book, args.OptionalId("questId") ?? throw new RuleException("missing-argument", "questId"),
                args.OptionalId("itemId") ?? throw new RuleException("missing-argument", "itemId"));
            return true;
        }
        if (!TryPosition(operation.CharacterId, out var territory, out var feet))
            throw new RuleException("story-no-position", "請先進入城鎮或野外。");
        switch (kind)
        {
            case "story-accept":
                result = runs.StoryAccept(operation, Book, args.OptionalId("questId") ?? throw new RuleException("missing-argument", "questId"),
                    territory, feet.X, feet.Y, feet.Z);
                return true;
            case "story-interact":
            case "story-advance":
                result = runs.StoryInteract(operation, Book, args.OptionalId("targetId") ?? throw new RuleException("missing-argument", "targetId"),
                    territory, feet.X, feet.Y, feet.Z);
                return true;
            case "story-turn-in":
            {
                var questId = args.OptionalId("questId") ?? throw new RuleException("missing-argument", "questId");
                var quest = Book.Quests.GetValueOrDefault(questId) ?? throw new RuleException("story-unknown-quest", "Unknown quest.");
                var target = quest.Steps.Where(s => s.Seq == 255).SelectMany(s => s.Targets).FirstOrDefault() ?? quest.Target;
                result = runs.StoryInteract(operation, Book, target.Id, territory, feet.X, feet.Y, feet.Z);
                return true;
            }
            default: throw new RuleException("unknown-command", kind);
        }
    }
}
