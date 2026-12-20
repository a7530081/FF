using System.Text.Json;
using System.Text.Json.Serialization;

namespace Reimagined.Runs;

// Main scenario quest step runtime (docs/main-scenario.md section 6.4, docs/server-v31.md "Main scenario step runtime").
// Data-driven from data/story/msq/chain.json and quests/<id>.json (local TC sheets). One generic step machine; nothing
// here is quest-specific. A step that cannot be bound to served content is reported as blocked, never faked.

/// <summary>Persisted per career (Career.Story). Completed quests live in Career.MainScenario.CompletedQuestIds.</summary>
public sealed class StoryProgress
{
    public SortedDictionary<int, StoryQuestState> Active { get; set; } = new();
    /// <summary>Optional-reward preference per quest (item id); without one the default rule picks (see StoryBook.DefaultOption).</summary>
    public SortedDictionary<int, int> RewardChoices { get; set; } = new();
    /// <summary>What each turn-in granted (gil, experience, items), for the client and for audits.</summary>
    public SortedDictionary<int, StoryTurnIn> TurnIns { get; set; } = new();
    /// <summary>Bounded log of what just happened (accept, step, kill, turn-in), so the client can show the line, scene and grant.</summary>
    public List<StoryEventRecord> Recent { get; set; } = [];
    public long EventSequence { get; set; }
    public const int RecentLimit = 16;
    /// <summary>Set by the first npc-interact: from then on NPC parts (talk, deliver, report) complete through npc-interact +
    /// scene-result instead of on arrival (arrival stays the rule for objects, aetherytes, areas and for clients that never talk).</summary>
    public bool Interactive { get; set; }
    /// <summary>The open interaction (npc-interact token not yet answered by scene-result), so a reconnecting client can finish it.</summary>
    public StoryPendingInteraction? Pending { get; set; }
    /// <summary>Answered interactions (bounded): a repeated scene-result token replays the same applied list.</summary>
    public List<StoryResolvedInteraction> Resolved { get; set; } = [];
    public const int ResolvedLimit = 16;
}

/// <summary>A scene call whose return value the server needs back (decoded call id in the scene file, e.g. QuestOffer = call 3).</summary>
public sealed record StorySceneExpect(int Scene, int CallId, string Method, int Choices);
/// <summary>The open npc-interact (persisted). Position is the NPC placement's (the quest reach is evaluated there).</summary>
public sealed record StoryPendingInteraction(string Token, int NpcId, long InstanceId, string? NpcName, string Kind, int? QuestId, int? TodoIndex,
    string? Script, IReadOnlyList<int> Scenes, string? Play, string? Basis, IReadOnlyList<StorySceneExpect> Expects, string? Station,
    int Territory, double X, double Y, double Z);
public sealed record StoryAppliedView(string Kind, int? QuestId, int? TodoIndex);
public sealed record StoryResolvedInteraction(string Token, IReadOnlyList<StoryAppliedView> Applied);
/// <summary>What talking to an NPC does right now (StoryBook.PlanInteraction).</summary>
public sealed record StoryInteractionPlan(string Kind, int QuestId, int? TodoIndex, StorySceneRef? Scene);

/// <summary>One applied quest event. Cutscenes are references (skippable); TodoKey/JournalKey index the quest text sheet.</summary>
public sealed record StoryEventRecord(long Sequence, string Kind, int QuestId, string QuestName, int TodoIndex, string TodoKey, string Text,
    string? JournalKey, IReadOnlyList<StoryCutscene> Cutscenes, IReadOnlyList<string> Grants)
{
    /// <summary>View-only: the client scene(s) to play for this event (never persisted; filled by StoryBook.View).</summary>
    public StorySceneRef? Scene { get; init; }
}

/// <summary>Client quest scene(s) (OnSceneNNNNN in data/story/scenes/&lt;questId&gt;.json) and the mapping rule that chose them
/// (structure / speaker-join / inferred-name / inferred-order; tools/story/build_scene_map.py, docs/quest-scenes.md).</summary>
/// Play: "in-order" (accept: offer scene then accepted scene) or "primary-then-alternates" (a step: Scenes[0] is the scene of the
/// interaction, the rest are the same speaker's follow-up/repeat/branch scenes, whose order of use is not proven).
public sealed record StorySceneRef(IReadOnlyList<int> Scenes, string Basis, string Play = "in-order");
public sealed record StoryQuestScenes(string Script, StorySceneRef? Accept, StorySceneRef? TurnIn, bool Complete, string? Basis);
/// <summary>Per-quest scene map loaded from data/story/msq/scene-map.json.</summary>
public sealed record StorySceneMap(StorySceneRef? Accept, StorySceneRef? TurnIn, IReadOnlyDictionary<string, StorySceneRef> Steps, bool Complete, string? Basis)
{
    /// <summary>Exact (ToDo, target) entry; null when that target is unmapped.</summary>
    public StorySceneRef? Step(int todoIndex, int targetId) => Steps.GetValueOrDefault($"{todoIndex}:{targetId}");
    /// <summary>For an event that only knows the ToDo: the scene when every target of that ToDo maps to the same scenes, else null.</summary>
    public StorySceneRef? StepOfTodo(int todoIndex, int targetCount)
    {
        var entries = Steps.Where(s => s.Key.StartsWith(todoIndex + ":", StringComparison.Ordinal)).Select(s => s.Value).ToArray();
        return entries.Length == targetCount && entries.Length > 0 && entries.All(e => e.Scenes.SequenceEqual(entries[0].Scenes)) ? entries[0] : null;
    }
}

public sealed class StoryQuestState
{
    /// <summary>Completed parts: "t{todo}" for a whole ToDo, "t{todo}:{targetId}" for one target of a multi-target ToDo.</summary>
    public SortedSet<string> Done { get; set; } = new(StringComparer.Ordinal);
    /// <summary>Kills counted per ToDo index.</summary>
    public SortedDictionary<int, int> Kills { get; set; } = new();
}

public sealed record StoryTurnIn(long Gil, long Experience, string JobId, IReadOnlyList<string> Items, IReadOnlyList<string> Unlocks);

/// <summary>A position on a territory the server serves (TerritoryId) taken from the quest's Level row (SourceTerritoryId).</summary>
public sealed record StoryPoint(int TerritoryId, int SourceTerritoryId, long LevelId, double X, double Y, double Z, double Radius);
public sealed record StoryTarget(string Kind, int Id, string Name, StoryPoint? Where);
/// <summary>One original ToDo after adaptation. Type: talk, deliver, interact, attune, travel, defeat, instance, battle (qb-adapt-v1).</summary>
public sealed record StoryStep(int TodoIndex, int Seq, string Type, string TodoKey, string Text, IReadOnlyList<StoryTarget> Targets,
    int Count, int BNpcNameId, string? BNpcName, string Basis, string? Adaptation, string? Blocked, IReadOnlyList<StoryQuestSpawn>? Spawns = null)
{
    /// <summary>True when a kill of this BNpcName counts for the step (the bound name, or one of its quest-layer spawns).</summary>
    public bool Counts(int bnpcNameId) => BNpcNameId == bnpcNameId || Spawns?.Any(s => s.BNpcNameId == bnpcNameId) == true;
}
/// <summary>
/// A quest-layer enemy (ENEMY# layout instance) that the field world places while its step is current ("quest-spawn-v1").
/// Position from the quest's Level/ENEMY row or the binding file; BNpcName via the bindings policy (Label says which).
/// </summary>
public sealed record StoryQuestSpawn(int QuestId, int TodoIndex, long LayoutInstanceId, int BNpcNameId, string Name, int BNpcBaseId, int Level,
    int TerritoryId, double X, double Y, double Z, double Yaw, string? ModelPath, string Label)
{
    public string Key => $"q{QuestId}.{TodoIndex}.{LayoutInstanceId}";
    /// <summary>Optional Level 49 trigger in world coordinates. The ENEMY layout still determines the monster's home.</summary>
    [JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingDefault)]
    public QuestTriggerCenter? TriggerPosition { get; init; }
    [JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingDefault)]
    public float TriggerRadius { get; init; }
    [JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingDefault)]
    public int SubdueItem { get; init; }
}
// SaveStore detaches operation results through JSON. Vector3 has fields rather
// than properties, which would silently deserialize every center to (0,0,0).
public readonly record struct QuestTriggerCenter(float X, float Y, float Z);

public sealed record StoryItem(int ItemId, string Name, int Count);
public sealed record StoryCutscene(string Instruction, int CutsceneId, string? Path);
public sealed record StoryLine(string Key, string Text);
public sealed record StoryQuest(int Id, string Name, int Order, int Level, IReadOnlyList<int> Previous, bool PreviousAny,
    int? StartClassJobId, string? AlternativeGroup, StoryTarget Issuer, StoryTarget Target, IReadOnlyList<StoryStep> Steps, long Gil,
    long Experience, IReadOnlyList<StoryItem> Items, IReadOnlyList<StoryItem> OptionalItems, IReadOnlyList<string> Unlocks,
    IReadOnlyList<string> EventItems, IReadOnlyList<StoryCutscene> Cutscenes, string TextSheet,
    IReadOnlyDictionary<string, int> Speakers, IReadOnlyList<StoryLine> Journal, string? Blocked, string File);

// ---- client contract (state.quests) ----
public sealed record StoryObjectiveView(int QuestId, string QuestName, int TodoIndex, int Seq, string Type, string Text, string TodoKey,
    string TargetKind, int TargetId, string TargetName, int TerritoryId, double X, double Y, double Z, double Radius,
    int Progress, int Count, int BNpcNameId, string? Adaptation, double? Distance, StorySceneRef? Scene = null, string? Source = null);
public sealed record StoryQuestView(int Id, string Name, int Level, bool ReadyToTurnIn, IReadOnlyList<StoryObjectiveView> Objectives,
    StoryLine? Journal, IReadOnlyList<StoryCutscene> Cutscenes, StoryDialogueRef Dialogue, StoryRewardView Rewards, StoryQuestScenes? Scenes = null);
public sealed record StoryDialogueRef(string Sheet, IReadOnlyDictionary<string, int> Speakers, bool Skippable, string Command);
public sealed record StoryRewardView(long Gil, long Experience, IReadOnlyList<StoryItem> Items, IReadOnlyList<StoryItem> Options, int? ChosenOption);
public sealed record StoryAvailableView(int Id, string Name, int Level, bool LevelMet, StoryObjectiveView Issuer, StoryQuestScenes? Scenes = null);
public sealed record StoryBlockedView(int Id, string Name, int Order, string Reason);
public sealed record StoryStateView(string Rule, string Route, IReadOnlyList<StoryQuestView> Active, IReadOnlyList<StoryAvailableView> Available,
    StoryObjectiveView? Guide, StoryBlockedView? Blocked, int CompletedOnRoute, int RouteLength, IReadOnlyList<StoryEventRecord> Recent,
    StoryPendingInteraction? PendingInteraction = null, bool Interactive = false);

/// <summary>A pending arrival event the server turns into one idempotent mutation.</summary>
public sealed record StoryEvent(string Kind, int QuestId, int TodoIndex, int TargetId, string Key);

public sealed partial class StoryBook
{
    public const string Rule = "msq-step-runtime-v1";
    /// <summary>Project rule: reach distance for NPCs, objects and aetherytes (planar metres; vertical tolerance below).</summary>
    public const double ReachRange = 4.0, AetheryteRange = 6.0, VerticalTolerance = 6.0;
    /// <summary>Project balance "msq-xp-v1": 100 plus the career-experience gap from this quest's level to the next route quest's level.</summary>
    public const string ExperienceRule = "msq-xp-v1";

    private readonly Dictionary<int, StoryQuest> quests = [];
    private readonly Dictionary<string, IReadOnlyList<int>> routes = new(StringComparer.Ordinal);
    private readonly Dictionary<string, IReadOnlyList<int>> groups = new(StringComparer.Ordinal);
    private readonly Dictionary<int, StorySceneMap> sceneMaps = [];
    public IReadOnlyDictionary<int, StoryQuest> Quests => quests;
    public IReadOnlyDictionary<int, StorySceneMap> SceneMaps => sceneMaps;
    public IReadOnlyDictionary<string, IReadOnlyList<int>> Routes => routes;
    public string Directory { get; }

    /// <summary>TC ClassJob row of each start class (ClassJob sheet ids; start-class variants use Quest.ClassJobUnlock).</summary>
    public static readonly IReadOnlyDictionary<string, int> ClassJobIds = new Dictionary<string, int>(StringComparer.Ordinal)
    { ["GLA"] = 1, ["PGL"] = 2, ["MRD"] = 3, ["LNC"] = 4, ["ARC"] = 5, ["CNJ"] = 6, ["THM"] = 7, ["ACN"] = 26, ["ROG"] = 29 };

    private StoryBook(string directory) => Directory = directory;

    /// <param name="serve">Source TerritoryType, its bg path and TerritoryType.TerritoryIntendedUse -> the served territory showing the
    /// same scene (or null when not built).</param>
    /// <param name="fieldName">Served territory + BNpcName id -> true when the open field places monsters of that name there.</param>
    public static StoryBook Load(string msqDirectory, Func<int, string?, int, int?> serve, Func<int, int, bool> fieldName)
    {
        var book = new StoryBook(msqDirectory);
        using var chain = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(msqDirectory, "chain.json")));
        var root = chain.RootElement;
        var bgByTerritory = new Dictionary<int, (string Bg, int Use)>();
        foreach (var t in root.GetProperty("uldahTerritoryOrder").EnumerateArray())
            if (t.TryGetProperty("bg", out var bg) && bg.ValueKind == JsonValueKind.String)
                bgByTerritory[t.GetProperty("territoryId").GetInt32()] = (bg.GetString()!, Int(t, "intendedUse"));
        foreach (var route in root.GetProperty("routes").EnumerateObject())
            book.routes[route.Name] = route.Value.EnumerateArray().Select(v => v.GetInt32()).ToArray();
        foreach (var group in root.GetProperty("alternativeGroups").EnumerateObject())
            book.groups[group.Name] = group.Value.EnumerateArray().Select(v => v.GetInt32()).ToArray();
        var groupOf = book.groups.SelectMany(g => g.Value.Select(id => (id, g.Key))).GroupBy(x => x.id).ToDictionary(g => g.Key, g => g.First().Key);
        var level = new Dictionary<int, int>();
        foreach (var q in root.GetProperty("quests").EnumerateArray()) level[q.GetProperty("id").GetInt32()] = q.GetProperty("level").GetInt32();
        // Experience: next route quest with a different alternative group (variants count once).
        var experience = new Dictionary<int, long>();
        static long Threshold(int l) => 50L * l * (l - 1);
        foreach (var route in book.routes.Values)
            for (var i = 0; i < route.Count; i++)
            {
                var id = route[i];
                var group = groupOf.GetValueOrDefault(id);
                var next = route.Skip(i + 1).FirstOrDefault(n => group is null || groupOf.GetValueOrDefault(n) != group);
                var gap = next == 0 ? 0 : Math.Max(0, Threshold(level.GetValueOrDefault(next, 1)) - Threshold(level.GetValueOrDefault(id, 1)));
                experience.TryAdd(id, 100 + gap);
            }
        var bindings = LoadEnemyBindings(Path.Combine(msqDirectory, "enemy-bindings.json"));
        foreach (var (id, map) in LoadSceneMap(Path.Combine(msqDirectory, "scene-map.json"))) book.sceneMaps[id] = map;
        foreach (var (id, battle) in LoadBattles(Path.Combine(msqDirectory, "quest-battle-adaptations.json"))) book.battles[id] = battle;
        int? Serve(int territory) => bgByTerritory.TryGetValue(territory, out var info) ? serve(territory, info.Bg, info.Use) : serve(territory, null, -1);
        foreach (var file in System.IO.Directory.EnumerateFiles(Path.Combine(msqDirectory, "quests"), "*.json"))
        {
            StoryQuest quest;
            try
            {
                using var document = JsonDocument.Parse(File.ReadAllBytes(file));
                quest = Compile(document.RootElement, Serve, fieldName, experience, groupOf, file, bindings, book.battles);
            }
            catch (Exception error) when (error is JsonException or KeyNotFoundException or InvalidOperationException or FormatException or IndexOutOfRangeException)
            {
                // One bad quest file never stops the server: the quest is reported blocked with the data error.
                if (!int.TryParse(Path.GetFileNameWithoutExtension(file), out var badId)) continue;
                var none = new StoryTarget("none", 0, "", null);
                quest = new(badId, "#" + badId, 0, 1, [], false, null, groupOf.GetValueOrDefault(badId), none, none, [], 0, 0, [], [], [], [], [], "",
                    new Dictionary<string, int>(), [], "data error in " + Path.GetFileName(file) + ": " + error.Message, file);
            }
            book.quests[quest.Id] = quest;
        }
        return book;
    }

    private static string Str(JsonElement e, string key) =>
        e.TryGetProperty(key, out var v) && v.ValueKind == JsonValueKind.String ? v.GetString() ?? "" : "";
    private static int Int(JsonElement e, string key) =>
        e.TryGetProperty(key, out var v) && v.ValueKind == JsonValueKind.Number ? v.GetInt32() : 0;

    private static StoryPoint? Point(JsonElement placement, Func<int, int?> serve)
    {
        if (placement.ValueKind != JsonValueKind.Object || !placement.TryGetProperty("position", out var p) ||
            p.ValueKind != JsonValueKind.Array || p.GetArrayLength() < 3) return null;
        var source = Int(placement, "territoryId");
        if (serve(source) is not { } served) return null;
        var xyz = p.EnumerateArray().Select(v => v.GetDouble()).ToArray();
        return new(served, source, placement.TryGetProperty("levelId", out var l) ? l.GetInt64() : 0, xyz[0], xyz[1], xyz[2],
            placement.TryGetProperty("radius", out var r) ? r.GetDouble() : 1);
    }

    /// <summary>Scene map (tools/story/build_scene_map.py). Missing or unreadable file = no scene references (the runtime still works).</summary>
    public static IReadOnlyDictionary<int, StorySceneMap> LoadSceneMap(string path)
    {
        var result = new Dictionary<int, StorySceneMap>();
        if (!File.Exists(path)) return result;
        try
        {
            using var document = JsonDocument.Parse(File.ReadAllBytes(path));
            if (!document.RootElement.TryGetProperty("quests", out var all)) return result;
            foreach (var entry in all.EnumerateObject())
            {
                if (!int.TryParse(entry.Name, out var id)) continue;
                var q = entry.Value;
                StorySceneRef? accept = q.TryGetProperty("accept", out var a) && a.ValueKind == JsonValueKind.Object
                    ? new(a.GetProperty("scenes").EnumerateArray().Select(v => v.GetInt32()).ToArray(), "structure") : null;
                StorySceneRef? turnIn = q.TryGetProperty("turnIn", out var t) && t.ValueKind == JsonValueKind.Object
                    ? new([t.GetProperty("scene").GetInt32()], "structure") : null;
                var steps = new Dictionary<string, StorySceneRef>(StringComparer.Ordinal);
                if (q.TryGetProperty("steps", out var list) && list.ValueKind == JsonValueKind.Array)
                    foreach (var s in list.EnumerateArray())
                    {
                        var scenes = s.GetProperty("scenes").EnumerateArray().Select(v => v.GetInt32()).ToArray();
                        if (scenes.Length > 0) steps.TryAdd($"{Int(s, "todoIndex")}:{Int(s, "id")}", new(scenes, Str(s, "basis"), "primary-then-alternates"));
                    }
                result[id] = new(accept, turnIn, steps, q.TryGetProperty("complete", out var c) && c.ValueKind == JsonValueKind.True,
                    Str(q, "basis") is { Length: > 0 } b ? b : null);
            }
        }
        catch (JsonException) { result.Clear(); }
        return result;
    }

    public StoryQuestScenes? ScenesOf(int questId) =>
        sceneMaps.TryGetValue(questId, out var m) ? new($"data/story/scenes/{questId}.json", m.Accept, m.TurnIn, m.Complete, m.Basis) : null;

    private StorySceneRef? SceneFor(int questId, StoryStep? step, int targetId)
    {
        if (!sceneMaps.TryGetValue(questId, out var m)) return null;
        if (step is null) return m.Accept;
        if (step.Seq == 255) return m.TurnIn;
        if (step.Type == "battle")
            return battles.TryGetValue(questId, out var qb) ? new([qb.YesNoScene], $"{StoryQuestBattle.Rule}: YesNoQuestBattle scene of the decoded quest Lua") : null;
        return step.Type is "defeat" or "instance" ? null : m.Step(step.TodoIndex, targetId);
    }

    /// <summary>One kill-target binding from data/story/msq/enemy-bindings.json (tools/story/build_enemy_bindings.py).</summary>
    public sealed record EnemyBinding(int QuestId, string Instruction, long LayoutInstanceId, int BNpcBaseId, int BNpcNameId, string Name, string Status,
        string? Use = null, int TerritoryId = 0, double[]? Position = null, double Yaw = 0, int Level = 0, string? ModelPath = null)
    {
        /// <summary>How the runtime labels a used binding (null: not used). Names and levels in the file are reference-derived (3.3-era captures).</summary>
        public string Label => Use switch
        {
            "strict" => "reference-derived binding (3.3-era capture, same instance id and BNpcBase; TC name verbatim)",
            "drift" => "reference-derived binding, position drift flagged (capture 1-10 m from the 7.3 Level row)",
            "presumed" => "presumed binding: single-consistent candidate named in the quest's own ToDo text (reference-derived)",
            _ => "",
        };
    }

    /// <summary>
    /// The separate binding file (schema 1: quests.{questId}.enemies.{ENEMY#} with status, bNpcNameId, tcName). Only status
    /// "name-bound-reference" binds; "name-bound-reference-position-drift" (capture 1-10 m from the Level row) and
    /// "unresolved" are kept with their status so the quest reports why it stays blocked. Unresolved candidates never bind.
    /// Missing or unreadable file: no bindings.
    /// </summary>
    public static IReadOnlyDictionary<int, EnemyBinding[]> LoadEnemyBindings(string path)
    {
        var found = new List<EnemyBinding>();
        if (!File.Exists(path)) return new Dictionary<int, EnemyBinding[]>();
        try
        {
            using var document = JsonDocument.Parse(File.ReadAllBytes(path));
            if (!document.RootElement.TryGetProperty("quests", out var quests) || quests.ValueKind != JsonValueKind.Object)
                return new Dictionary<int, EnemyBinding[]>();
            foreach (var quest in quests.EnumerateObject())
            {
                if (!int.TryParse(quest.Name, out var questId) || !quest.Value.TryGetProperty("enemies", out var enemies) ||
                    enemies.ValueKind != JsonValueKind.Object) continue;
                foreach (var enemy in enemies.EnumerateObject())
                {
                    var e = enemy.Value;
                    static int Id(JsonElement e, string a, string b) =>
                        e.TryGetProperty(a, out var v) && v.ValueKind == JsonValueKind.Number ? v.GetInt32() :
                        e.TryGetProperty(b, out var w) && w.ValueKind == JsonValueKind.Number ? w.GetInt32() : 0;
                    var layout = e.TryGetProperty("layoutInstanceId", out var l) && l.ValueKind == JsonValueKind.Number ? l.GetInt64() : 0;
                    var status = Str(e, "status");
                    var nameId = Id(e, "bNpcNameId", "bnpcNameId");
                    var name = Str(e, "tcName");
                    string? use = status switch { "name-bound-reference" => "strict", "name-bound-reference-position-drift" => "drift", _ => null };
                    // Policy (coordinator 2026-12-05): a single-consistent candidate is used only when the quest's own ToDo
                    // text names the same monster, and is marked presumed. Ambiguous candidates never bind.
                    if (use is null && Str(e, "candidateKind") == "single-consistent" && e.TryGetProperty("candidates", out var candidates) &&
                        candidates.ValueKind == JsonValueKind.Array && candidates.GetArrayLength() > 0)
                    {
                        var first = candidates[0];
                        var todoText = e.TryGetProperty("todo", out var todo) && todo.ValueKind == JsonValueKind.Object ? Str(todo, "text") : "";
                        var candidateName = Str(first, "name");
                        if (candidateName.Length > 0 && todoText.Contains(candidateName, StringComparison.Ordinal))
                        { use = "presumed"; nameId = Int(first, "bnpcNameId"); name = candidateName; }
                    }
                    var position = e.TryGetProperty("position", out var pos) && pos.ValueKind == JsonValueKind.Array && pos.GetArrayLength() >= 3
                        ? pos.EnumerateArray().Select(x => x.GetDouble()).ToArray() : null;
                    var territoryId = e.TryGetProperty("territory", out var terr) && terr.ValueKind == JsonValueKind.Object ? Int(terr, "id") : 0;
                    var model = e.TryGetProperty("identityEvidence", out var identity) && identity.ValueKind == JsonValueKind.Object ? Str(identity, "nativeModelPath") : "";
                    found.Add(new(questId, enemy.Name, layout, Id(e, "bNpcBaseId", "bnpcBaseId"), nameId, name, status, use, territoryId, position,
                        e.TryGetProperty("yaw", out var yaw) && yaw.ValueKind == JsonValueKind.Number ? yaw.GetDouble() : 0, Int(e, "level"),
                        model.Length > 0 ? model : null));
                }
            }
        }
        catch (JsonException) { return new Dictionary<int, EnemyBinding[]>(); }
        return found.GroupBy(b => b.QuestId).ToDictionary(g => g.Key, g => g.ToArray());
    }

    /// <summary>Strictly bound entries (the only ones the runtime uses).</summary>
    private static bool Bound(EnemyBinding b) => b.Use is not null && b.BNpcNameId > 0 && b.Name.Length > 0;

    private static StoryQuest Compile(JsonElement q, Func<int, int?> serve, Func<int, int, bool> fieldName,
        IReadOnlyDictionary<int, long> experience, IReadOnlyDictionary<int, string> groupOf, string file,
        IReadOnlyDictionary<int, EnemyBinding[]> bindings, IReadOnlyDictionary<int, StoryQuestBattle> battles)
    {
        var id = q.GetProperty("id").GetInt32();
        var requirements = q.GetProperty("requirements");
        var previous = requirements.GetProperty("previousQuests").EnumerateArray().Select(p => p.GetProperty("id").GetInt32()).ToArray();
        int? variant = requirements.TryGetProperty("startClassVariant", out var v) && v.ValueKind == JsonValueKind.Object ? Int(v, "classJobId") : null;
        StoryTarget Npc(string key)
        {
            var e = q.GetProperty(key);
            var placement = e.TryGetProperty("placement", out var p) ? p : default;
            return new(Str(e, "kind"), Int(e, "id"), Str(e, "name"), Point(placement, serve));
        }
        var issuer = Npc("issuer");
        var target = Npc("target");
        var text = q.GetProperty("text");
        var todoKeys = text.TryGetProperty("todo", out var todoRows) ? todoRows.EnumerateArray().Select(r => Str(r, "key")).ToHashSet(StringComparer.Ordinal) : [];
        var enemies = q.GetProperty("enemies").EnumerateArray().ToArray();
        var hasItems = q.GetProperty("itemsUsed").GetArrayLength() > 0;
        var contentNotes = new List<string>();
        var content = q.GetProperty("content");
        foreach (var b in content.GetProperty("questBattles").EnumerateArray())
            contentNotes.Add($"QuestBattle {Int(b, "questBattleId")} (TerritoryType {string.Join("/", b.GetProperty("territoryIds").EnumerateArray().Select(t => t.GetInt32()))})");
        foreach (var ic in content.GetProperty("instanceContent").EnumerateArray())
            contentNotes.Add($"instance {Str(ic, "name")} (TerritoryType {Int(ic, "territoryId")})");
        var steps = new List<StoryStep>();
        var questLevel = Math.Max(1, Int(requirements, "classJobLevel"));
        // quest-spawn-v1: every ENEMY# layout instance of the quest with a usable BNpcName (its own row, or a binding used by
        // the policy) and a position on a served territory. Null when any instance lacks one (the step then stays blocked).
        StoryQuestSpawn[]? QuestSpawns(int todoIndex)
        {
            var list = new List<StoryQuestSpawn>();
            foreach (var e in enemies)
            {
                long layout = Int(e, "layoutInstanceId");
                if (layout <= 0) continue;
                var bound = bindings.GetValueOrDefault(id)?.FirstOrDefault(b => Bound(b) && b.LayoutInstanceId == layout);
                int nameId = Int(e, "bnpcNameId"), baseId = Int(e, "bnpcBaseId"), level = questLevel, source = Int(e, "territory");
                string name = Str(e, "name"), label = "quest's own ENEMY row: " + Str(e, "basis");
                double[]? xyz = e.TryGetProperty("position", out var p) && p.ValueKind == JsonValueKind.Array && p.GetArrayLength() >= 3
                    ? p.EnumerateArray().Select(v => v.GetDouble()).ToArray() : null;
                double yaw = 0; string? model = null;
                if (nameId <= 0 && bound is not null)
                {
                    nameId = bound.BNpcNameId; name = bound.Name; baseId = bound.BNpcBaseId; label = bound.Label;
                    xyz ??= bound.Position; source = source == 0 ? bound.TerritoryId : source; yaw = bound.Yaw; model = bound.ModelPath;
                    if (bound.Level > 0) level = bound.Level;
                }
                else if (bound is not null) { yaw = bound.Yaw; model = bound.ModelPath; if (bound.Level > 0) level = bound.Level; source = source == 0 ? bound.TerritoryId : source; }
                if (nameId <= 0 || name.Length == 0 || xyz is null || source == 0 || serve(source) is not { } served) return null;
                list.Add(new(id, todoIndex, layout, nameId, name, baseId, level, served, xyz[0], xyz[1], xyz[2], yaw, model, label));
            }
            return list.Count > 0 ? list.ToArray() : null;
        }
        StoryStep SpawnStep(int index, int seq, string key, string todoText, int qty, StoryQuestSpawn[] spawns, string basis) =>
            new(index, seq, "defeat", key, todoText,
                [new("bnpc", spawns[0].BNpcNameId, spawns[0].Name, new StoryPoint(spawns[0].TerritoryId, spawns[0].TerritoryId, spawns[0].LayoutInstanceId,
                    spawns[0].X, spawns[0].Y, spawns[0].Z, 6))],
                qty > 0 ? Math.Min(qty, spawns.Length) : spawns.Length, spawns[0].BNpcNameId, spawns[0].Name,
                basis + "; quest-spawn-v1: " + string.Join(", ", spawns.Select(s => $"{s.LayoutInstanceId}->{s.BNpcNameId} {s.Name}").Distinct()) + "; " +
                string.Join("; ", spawns.Select(s => s.Label).Distinct()),
                "auto: the quest's enemies appear at their layout positions while this step is current (object inspection is not required); kills of them count",
                null, spawns);
        foreach (var todo in q.GetProperty("objectives").GetProperty("todos").EnumerateArray())
        {
            var index = Int(todo, "index");
            var seq = Int(todo, "completesSeq");
            var todoText = Str(todo, "text");
            var key = todoKeys.Contains($"TODO_{index:00}") ? $"TODO_{index:00}" : "";
            var qty = Int(todo, "qty");
            var levels = todo.GetProperty("levelDetails").EnumerateArray().ToArray();
            var rawTargets = todo.GetProperty("targets").EnumerateArray().ToArray();
            var kinds = rawTargets.Select(t => Str(t, "kind")).ToHashSet(StringComparer.Ordinal);
            StoryPoint? LevelFor(int objectId) => levels.Where(l => Int(l, "object") == objectId).Select(l => Point(l, serve)).FirstOrDefault()
                ?? (levels.Length == 1 ? Point(levels[0], serve) : null);
            string? MissingTerritory() => levels.Select(l => Int(l, "territoryId")).FirstOrDefault(t => serve(t) is null) is var t && t != 0
                ? $"territory {t} ({levels.First(l => Int(l, "territoryId") == t).GetProperty("territoryName").GetString()}) is not built on the server" : null;
            if (kinds.Contains("special"))
            {
                var special = rawTargets.First(t => Str(t, "kind") == "special");
                var pseudo = Int(special, "id");
                // A content listener with no quest battle and no instance (e.g. 67168/69599 「前往石之家」) completes on entering the
                // territory of its Level row: a travel step to that point (decoded script: the step ends on entering TerritoryType 351).
                if (pseudo == 5020000 && contentNotes.Count == 0 && levels.Select(l => Point(l, serve)).FirstOrDefault(p => p is not null) is { } entry)
                {
                    steps.Add(new(index, seq, "travel", key, todoText, [new("area", 0, Str(levels[0], "territoryName"), entry with { Radius = 30 })], 1, 0, null,
                        "local-sheet: pseudo listener 5020000 without QuestBattle/instance; Level row " + entry.LevelId + " (data/story/msq/quest-battles.json: territory entry)",
                        "auto: completes on arrival within 30 m of the territory's entry point", null));
                    continue;
                }
                // qb-adapt-v1: an adapted quest battle is a "battle" step launched by talking to the launch ToDo's NPC (the YesNo scene).
                if (pseudo == 5020000 && battles.TryGetValue(id, out var qb) && qb.ResultTodoIndex == index)
                {
                    // Launch point: the launch ToDo's NPC (kind npc), its event object (eobj), or the result ToDo's own area marker (area: no NPC;
                    // adapted, the duty starts on arrival within reach of the marker's Level row).
                    var launch = qb.LaunchKind == "area"
                        ? (levels.Select(l => Point(l, serve)).FirstOrDefault(p => p is not null) is { } areaPoint ? new StoryTarget("area", 0, Str(levels[0], "territoryName"), areaPoint) : null)
                        : steps.FirstOrDefault(s => s.TodoIndex == qb.LaunchTodoIndex)?.Targets.FirstOrDefault(t => t.Kind == (qb.LaunchKind == "eobj" ? "EObj" : "ENpcResident"));
                    steps.Add(new(index, seq, "battle", key, todoText, launch is null ? [] : [launch], 1, 0, null,
                        $"local-sheet: pseudo listener 5020000, QuestBattle {qb.QuestBattleId} (TerritoryType {qb.TerritoryTypeId}); " +
                        $"{StoryQuestBattle.Rule}: data/story/msq/quest-battle-adaptations.json; launch = ToDo {qb.LaunchTodoIndex} NPC, YesNo scene {qb.YesNoScene}",
                        qb.Label, launch?.Where is null ? $"quest battle {qb.QuestBattleId}: the launch NPC (ToDo {qb.LaunchTodoIndex}) has no served placement" : null));
                    continue;
                }
                if (pseudo == 5000000 && QuestSpawns(index) is { } groupSpawns)
                {
                    steps.Add(SpawnStep(index, seq, key, todoText, qty, groupSpawns, "local-sheet: pseudo listener 5000000 (quest enemy group)"));
                    continue;
                }
                var reason = pseudo switch
                {
                    5020000 when contentNotes.Count == 0 => "territory entry (no quest battle): " + (MissingTerritory() ?? "no Level placement for the entry"),
                    5020000 => "instanced battle " + (contentNotes.Count > 0 ? string.Join(", ", contentNotes) : "(content result)") +
                        ": no run route exists; the duty's enemies and win condition are not in local data (QuestBattle script)",
                    5010000 => "instance " + (contentNotes.Count > 0 ? string.Join(", ", contentNotes) : "(duty entry)") + ": territory not built",
                    _ when bindings.GetValueOrDefault(id)?.Where(Bound).ToArray() is { Length: > 0 } group &&
                           enemies.Select(e => (long)Int(e, "layoutInstanceId")).Where(x => x > 0).All(x => group.Any(b => b.LayoutInstanceId == x)) =>
                        "spawn-on-arrival quest enemy group: ENEMY# layout instances bound to BNpcName " +
                        string.Join("/", group.Select(b => $"{b.BNpcNameId} {b.Name}").Distinct()) +
                        " (enemy-bindings.json) need quest-layer spawning, not implemented in the field world yet",
                    _ => "quest enemy group: ENEMY# layout instances " + string.Join("/", enemies.Select(e => Int(e, "layoutInstanceId")).Where(x => x > 0)) +
                         " have no BNpcName binding (quest LGB layer)" +
                         (bindings.GetValueOrDefault(id) is { Length: > 0 } listed ? "; enemy-bindings.json: " + string.Join(", ", listed.Select(b => b.Instruction + " " + b.Status).Distinct()) : ""),
                };
                steps.Add(new(index, seq, pseudo == 5000000 ? "defeat" : "instance", key, todoText, [], 1, 0, null,
                    "local-sheet: pseudo listener " + pseudo, null, reason));
                continue;
            }
            if (kinds.Contains("BNpcBase"))
            {
                var baseIds = rawTargets.Where(t => Str(t, "kind") == "BNpcBase").Select(t => Int(t, "id")).Distinct().ToArray();
                // Binding rule: an ENEMY# small value equal to the listener's BNpcBase with exactly one captured BNpcName candidate
                // in the ToDo's territory, whose verbatim name appears in the ToDo text, and that the served field places.
                string? blocked = null;
                var boundBy = "presumed binding: the unique spawn-capture candidate named verbatim in the ToDo text (reference-derived 3.3-era capture; TC name verbatim)";
                int nameId = 0;
                string? name = null;
                var candidates = enemies.Where(e => baseIds.Contains(Int(e, "bnpcBaseId")) && e.TryGetProperty("bnpcNameCandidates", out _))
                    .SelectMany(e => e.GetProperty("bnpcNameCandidates").EnumerateArray()).ToArray();
                var territory = levels.Select(l => serve(Int(l, "territoryId"))).FirstOrDefault(x => x is not null);
                if (kinds.Contains("EObj") && QuestSpawns(index) is { } arrivalSpawns)
                {
                    steps.Add(SpawnStep(index, seq, key, todoText, qty, arrivalSpawns,
                        $"local-sheet kill listener BNpcBase {string.Join("/", baseIds)} with EObj (spawn-on-arrival enemies)"));
                    continue;
                }
                if (kinds.Contains("EObj"))
                {
                    var fileBound = bindings.GetValueOrDefault(id)?.Where(Bound).Select(b => b.LayoutInstanceId).ToHashSet() ?? [];
                    var resolved = enemies.Count(e => Int(e, "bnpcNameId") > 0 || fileBound.Contains(Int(e, "layoutInstanceId")));
                    blocked = resolved == enemies.Length && resolved > 0
                        ? $"spawn-on-arrival quest enemies ({resolved} ENEMY# instances bound to BNpcName {(Int(enemies[0], "bnpcNameId") is > 0 and var own ? $"{own} {Str(enemies[0], "name")}" : string.Join("/", bindings[id].Where(Bound).Select(b => $"{b.BNpcNameId} {b.Name}").Distinct()) + " (enemy-bindings.json)")}) need quest-layer spawning, not implemented in the field world yet"
                        : $"kill target unbound: ENEMY# layout instances {string.Join("/", enemies.Select(e => Int(e, "layoutInstanceId")).Where(x => x > 0))} (BNpcBase {string.Join("/", baseIds)}) have no BNpcName (quest LGB layer)" +
                          (bindings.GetValueOrDefault(id) is { Length: > 0 } listed ? "; enemy-bindings.json: " + string.Join(", ", listed.Select(b => b.Instruction + " " + b.Status).Distinct()) : "");
                }
                else if (MissingTerritory() is { } missing) blocked = missing;
                else if (bindings.GetValueOrDefault(id)?.Where(b => Bound(b) && (b.BNpcBaseId == 0 || baseIds.Contains(b.BNpcBaseId)))
                             .Select(b => (b.BNpcNameId, b.Name)).Distinct().ToArray() is { Length: > 0 } external)
                {
                    // Separate binding file (enemy-bindings.json, strict entries only): used only when it names exactly one BNpcName.
                    if (external.Length != 1) blocked = $"kill target ambiguous in enemy-bindings.json: {external.Length} BNpcNames for BNpcBase {string.Join("/", baseIds)}";
                    else
                    {
                        (nameId, name) = external[0];
                        boundBy = "BNpcName via data/story/msq/enemy-bindings.json: " + string.Join("; ", bindings[id].Where(b => Bound(b) && b.BNpcNameId == nameId).Select(b => b.Label).Distinct());
                        if (territory is null || !fieldName(territory.Value, nameId))
                            blocked = $"BNpcName {nameId} {name} (enemy-bindings.json) is not placed in the served field";
                    }
                }
                else if (candidates.Length != 1 || !todoText.Contains(Str(candidates[0], "name"), StringComparison.Ordinal))
                    blocked = $"kill target unbound: BNpcBase {string.Join("/", baseIds)} has {candidates.Length} BNpcName candidates, none confirmed by the ToDo text";
                else
                {
                    nameId = Int(candidates[0], "bnpcNameId");
                    name = Str(candidates[0], "name");
                    if (territory is null || !fieldName(territory.Value, nameId))
                        blocked = $"BNpcName {nameId} {name} is not placed in the served field";
                }
                var area = levels.Select(l => Point(l, serve)).FirstOrDefault(p => p is not null);
                var count = qty > 0 ? qty : 1;
                steps.Add(new(index, seq, "defeat", key, todoText,
                    [new("bnpc", nameId, name ?? "", area)], count, nameId, name,
                    $"local-sheet kill listener BNpcBase {string.Join("/", baseIds)}; {boundBy}; count = ToDoQty {qty}",
                    "auto: kills of the bound BNpcName anywhere in the served territory count (normal field combat)", blocked));
                continue;
            }
            var targets = rawTargets.Where(t => Str(t, "kind") is "ENpcResident" or "EObj" or "Aetheryte")
                .Select(t => new StoryTarget(Str(t, "kind"), Int(t, "id"), Str(t, "name"), LevelFor(Int(t, "id")))).ToList();
            if (targets.Count == 0 && levels.Length > 0)
                targets.Add(new("area", 0, Str(levels[0], "territoryName"), Point(levels[0], serve)));
            var type = kinds.Contains("Aetheryte") ? "attune" : kinds.Contains("EObj") ? "interact" : targets.All(t => t.Kind == "area") ? "travel"
                : hasItems && (todoText.Contains("交給", StringComparison.Ordinal) || todoText.Contains("查看", StringComparison.Ordinal)) ? "deliver" : "talk";
            var why = targets.Count == 0 ? "no ToDo target or Level placement in local data"
                : MissingTerritory() ?? (targets.Any(t => t.Where is null) ? "a target has no Level placement" : null);
            steps.Add(new(index, seq, type, key, todoText, targets, targets.Count, 0, null,
                "local-sheet: ToDo listener + Level row" + (type == "deliver" ? "; deliver = ToDo text verb with an ITEM# event item" : ""),
                type switch
                {
                    "talk" or "deliver" => targets.Count > 1 ? "auto: each recipient completes on arrival (no prompt)" : "auto: completes on arrival (no prompt)",
                    "attune" => "auto: attunes on arrival",
                    "interact" => "auto: completes on arrival at the object",
                    _ => "auto: completes on arrival",
                }, why));
        }
        var rewards = q.GetProperty("rewards");
        StoryItem Item(JsonElement e) => new(Int(e, "itemId"), Str(e, "name"), Math.Max(1, Int(e, "count")));
        var unlocks = rewards.GetProperty("unlocks").EnumerateArray().Select(u => Str(u, "kind") + ":" +
            (Str(u, "instruction") is { Length: > 0 } ins ? ins : Str(u, "name"))).ToArray();
        string? questBlocked = issuer.Where is null ? $"issuer {issuer.Name} stands in a territory that is not built on the server"
            : target.Where is null && steps.All(s => s.Seq != 255) ? "turn-in target has no served placement"
            : steps.Where(s => s.Blocked is not null).Select(s => $"ToDo {s.TodoIndex} ({s.Text}): {s.Blocked}").FirstOrDefault();
        return new(id, Str(q, "name"), q.GetProperty("order").GetInt32(), Math.Max(1, Int(requirements, "classJobLevel")), previous,
            Str(requirements, "previousQuestJoinMeaning") == "any", variant, groupOf.GetValueOrDefault(id), issuer, target, steps,
            Int(rewards, "gil"), experience.GetValueOrDefault(id, 100),
            rewards.GetProperty("items").EnumerateArray().Select(Item).ToArray(),
            rewards.GetProperty("optionalItems").EnumerateArray().Select(Item).ToArray(), unlocks,
            q.GetProperty("itemsUsed").EnumerateArray().Select(i => Str(i, "name")).ToArray(),
            q.GetProperty("cutscenes").EnumerateArray().Select(c => new StoryCutscene(Str(c, "instruction"), Int(c, "cutsceneId"),
                c.TryGetProperty("path", out var p) && p.ValueKind == JsonValueKind.String ? p.GetString() : null)).ToArray(),
            Str(text, "sheet"),
            text.TryGetProperty("speakers", out var sp) ? sp.EnumerateObject().ToDictionary(s => s.Name, s => s.Value.GetInt32()) : new Dictionary<string, int>(),
            text.TryGetProperty("journal", out var j) ? j.EnumerateArray().Select(r => new StoryLine(Str(r, "key"), Str(r, "text"))).ToArray() : [],
            questBlocked, file);
    }

    // ---- rules ----

    public string RouteOf(Career career) => routes.ContainsKey(career.OriginTownId ?? "uldah") ? career.OriginTownId ?? "uldah" : "uldah";

    /// <summary>Start-class variants: the character plays the variant of its start class; with none in the group, the first variant (adaptation).</summary>
    public bool VariantAllowed(Career career, StoryQuest quest)
    {
        if (quest.AlternativeGroup is not { } group || quest.StartClassJobId is null) return true;
        var mine = ClassJobIds.GetValueOrDefault(career.OriginalClass);
        var members = groups[group].Select(id => quests.GetValueOrDefault(id)).Where(q => q is not null).ToArray();
        return members.Any(q => q!.StartClassJobId == mine) ? quest.StartClassJobId == mine : members[0]!.Id == quest.Id;
    }

    public bool PrerequisitesMet(Career career, StoryQuest quest)
    {
        var done = career.MainScenario.CompletedQuestIds;
        if (quest.Previous.Count == 0) return true;
        return quest.PreviousAny ? quest.Previous.Any(done.Contains) : quest.Previous.All(done.Contains);
    }

    public IEnumerable<StoryQuest> Candidates(Career career)
    {
        var done = career.MainScenario.CompletedQuestIds;
        foreach (var id in routes[RouteOf(career)])
        {
            if (done.Contains(id) || career.Story.Active.ContainsKey(id) || !quests.TryGetValue(id, out var quest)) continue;
            if (!VariantAllowed(career, quest) || !PrerequisitesMet(career, quest)) continue;
            yield return quest;
        }
    }

    /// <summary>The current sequence: the lowest completesSeq whose ToDos are not all done (255, the report, comes last).</summary>
    public static int CurrentSeq(StoryQuest quest, StoryQuestState state) =>
        quest.Steps.Where(s => !StepDone(s, state)).Select(s => s.Seq).DefaultIfEmpty(-1).Min();

    public static bool StepDone(StoryStep step, StoryQuestState state) =>
        state.Done.Contains("t" + step.TodoIndex) ||
        step.Type == "defeat" && state.Kills.GetValueOrDefault(step.TodoIndex) >= step.Count;

    public static int StepProgress(StoryStep step, StoryQuestState state) =>
        state.Done.Contains("t" + step.TodoIndex) ? step.Count
        : step.Type == "defeat" ? Math.Min(step.Count, state.Kills.GetValueOrDefault(step.TodoIndex))
        : step.Targets.Count(t => state.Done.Contains($"t{step.TodoIndex}:{t.Id}"));

    public static bool Reach(StoryPoint? where, int territory, double x, double y, double z, double range)
    {
        if (where is null || where.TerritoryId != territory) return false;
        var dx = where.X - x; var dz = where.Z - z;
        return dx * dx + dz * dz <= range * range && Math.Abs(where.Y - y) <= VerticalTolerance;
    }

    public static double RangeOf(StoryStep step, StoryTarget target) => step.Type switch
    {
        "attune" => AetheryteRange,
        "travel" => Math.Max(ReachRange, target.Where?.Radius ?? 0),
        _ => ReachRange,
    };

    /// <summary>Arrival events at this position, in order (part completions, then the turn-in). Pure: the server applies them.</summary>
    /// <param name="npcParts">False once the client talks through npc-interact (career.Story.Interactive): ENpc parts then wait for scene-result.</param>
    public IReadOnlyList<StoryEvent> Arrivals(Career career, int territory, double x, double y, double z, bool npcParts = true)
    {
        var events = new List<StoryEvent>();
        foreach (var (questId, state) in career.Story.Active)
        {
            if (!quests.TryGetValue(questId, out var quest)) continue;
            var seq = CurrentSeq(quest, state);
            foreach (var step in quest.Steps.Where(s => s.Seq == seq && s.Type is not ("defeat" or "instance" or "battle") && !StepDone(s, state)))
                foreach (var target in step.Targets.Where(t => !state.Done.Contains($"t{step.TodoIndex}:{t.Id}") && (npcParts || t.Kind != "ENpcResident")))
                    if (Reach(target.Where, territory, x, y, z, RangeOf(step, target)))
                        events.Add(new(seq == 255 && quest.Steps.Count(s => s.Seq == 255) == 1 ? "turn-in" : "step", questId, step.TodoIndex, target.Id,
                            $"t{step.TodoIndex}-{target.Id}"));
        }
        return events;
    }

    public StoryStateView View(Career career, int jobLevel, int? territory, double x, double y, double z)
    {
        double? Distance(StoryPoint? p) => p is not null && territory == p.TerritoryId ? Math.Round(Math.Sqrt((p.X - x) * (p.X - x) + (p.Z - z) * (p.Z - z)), 1) : null;
        StoryObjectiveView Objective(StoryQuest quest, StoryStep? step, StoryTarget target, int progress, int count) =>
            new(quest.Id, quest.Name, step?.TodoIndex ?? -1, step?.Seq ?? 0, step?.Type ?? "accept", step?.Text ?? quest.Name, step?.TodoKey ?? "",
                target.Kind, target.Id, target.Name, target.Where?.TerritoryId ?? 0, target.Where?.X ?? 0, target.Where?.Y ?? 0, target.Where?.Z ?? 0,
                target.Where?.Radius ?? 0, progress, count, step?.BNpcNameId ?? 0, step?.Adaptation, Distance(target.Where),
                SceneFor(quest.Id, step, target.Id), step?.Basis);
        var active = new List<StoryQuestView>();
        foreach (var (questId, state) in career.Story.Active)
        {
            if (!quests.TryGetValue(questId, out var quest)) continue;
            var seq = CurrentSeq(quest, state);
            var objectives = quest.Steps.Where(s => s.Seq == seq && !StepDone(s, state)).SelectMany(step =>
                step.Type == "defeat" || step.Targets.Count == 0
                    ? new[] { Objective(quest, step, step.Targets.FirstOrDefault() ?? new("none", 0, "", null), StepProgress(step, state), step.Count) }
                    : step.Targets.Where(t => !state.Done.Contains($"t{step.TodoIndex}:{t.Id}"))
                        .Select(t => Objective(quest, step, t, StepProgress(step, state), step.Count))).ToArray();
            var journalIndex = Math.Min(quest.Journal.Count - 1, seq == 255 ? quest.Journal.Count - 1 : Math.Max(0, seq));
            active.Add(new(quest.Id, quest.Name, quest.Level, seq == 255, objectives, journalIndex >= 0 ? quest.Journal[journalIndex] : null,
                quest.Cutscenes, new(quest.TextSheet, quest.Speakers, true, "story-dialogue"),
                new(quest.Gil, quest.Experience, quest.Items, quest.OptionalItems,
                    career.Story.RewardChoices.TryGetValue(quest.Id, out var chosen) ? chosen : null), ScenesOf(quest.Id)));
        }
        var available = new List<StoryAvailableView>();
        StoryBlockedView? blocked = null;
        foreach (var quest in Candidates(career))
        {
            if (quest.Blocked is not null) { blocked ??= new(quest.Id, quest.Name, quest.Order, quest.Blocked); continue; }
            available.Add(new(quest.Id, quest.Name, quest.Level, jobLevel >= quest.Level, Objective(quest, null, quest.Issuer, 0, 1), ScenesOf(quest.Id)));
            if (available.Count >= 4) break;
        }
        // Guide: the nearest open objective of the first active quest, else the issuer of the first available quest.
        var guide = active.SelectMany(a => a.Objectives).Where(o => o.TerritoryId != 0)
            .OrderBy(o => o.Distance ?? double.MaxValue).FirstOrDefault()
            ?? available.Where(a => a.LevelMet).Select(a => a.Issuer).FirstOrDefault();
        var route = RouteOf(career);
        // Recent events carry the scene the client plays for them (accept / step / turn-in), from the scene map.
        var recent = career.Story.Recent.Select(e => sceneMaps.TryGetValue(e.QuestId, out var m)
            ? e with { Scene = e.Kind switch { "accept" => m.Accept, "turn-in" => m.TurnIn, "step" => quests.TryGetValue(e.QuestId, out var q) && q.Steps.FirstOrDefault(s => s.TodoIndex == e.TodoIndex) is { } st
                    ? m.StepOfTodo(e.TodoIndex, st.Targets.Count) : null, _ => null } } : e).ToArray();
        return new(Rule, route, active, available, guide, blocked,
            routes[route].Count(career.MainScenario.CompletedQuestIds.Contains), routes[route].Count, recent, career.Story.Pending, career.Story.Interactive);
    }

    /// <summary>
    /// What talking to this NPC does now, evaluated at the NPC's own placement (x, y, z): report ready, then a step part, then
    /// an offer (contract priority). Null when no main scenario quest uses this NPC here.
    /// </summary>
    public StoryInteractionPlan? PlanInteraction(Career career, int jobLevel, int npcId, int territory, double x, double y, double z)
    {
        StoryInteractionPlan? step = null;
        foreach (var e in Arrivals(career, territory, x, y, z).Where(e => e.TargetId == npcId))
        {
            var quest = quests[e.QuestId];
            var s = quest.Steps.Single(st => st.TodoIndex == e.TodoIndex);
            if (s.Seq == 255) return new("quest-turn-in", quest.Id, s.TodoIndex, SceneFor(quest.Id, s, npcId));
            step ??= new("quest-step", quest.Id, s.TodoIndex, SceneFor(quest.Id, s, npcId));
        }
        if (step is not null) return step;
        if (BattleAt(career, npcId, territory, x, y, z) is { } battle)
            return new("quest-battle", battle.Quest.Id, battle.Step.TodoIndex, SceneFor(battle.Quest.Id, battle.Step, npcId));
        var offer = Candidates(career).FirstOrDefault(q => q.Blocked is null && q.Issuer.Id == npcId && jobLevel >= q.Level &&
            Reach(q.Issuer.Where, territory, x, y, z, ReachRange));
        return offer is null ? null : new("quest-accept", offer.Id, null, SceneFor(offer.Id, null, npcId));
    }

    /// <summary>Quest-layer enemies the field world should place for this character now: spawns of current, unfinished defeat steps.</summary>
    public IReadOnlyList<StoryQuestSpawn> QuestSpawns(Career career, int territory) =>
        career.Story.Active.SelectMany(entry => quests.TryGetValue(entry.Key, out var quest)
            ? quest.Steps.Where(s => s.Spawns is not null && s.Seq == CurrentSeq(quest, entry.Value) && !StepDone(s, entry.Value))
                .SelectMany(s => s.Spawns!).Where(s => s.TerritoryId == territory)
            : []).ToArray();

    private readonly Dictionary<int, IReadOnlyList<StorySceneExpect>> expectCache = [];
    /// <summary>Methods whose return value changes what the server does (or that the scene branches on).</summary>
    public static readonly IReadOnlySet<string> InputMethods = new HashSet<string>(StringComparer.Ordinal)
    { "QuestOffer", "QuestReward", "YesNo", "YesNoQuestBattle", "Menu", "PointMenu", "NpcTrade", "Snipe" };

    /// <summary>Calls with a decoded id in the given scenes of data/story/scenes/&lt;questId&gt;.json whose results the server reads back.</summary>
    public IReadOnlyList<StorySceneExpect> Expects(int questId, IReadOnlyCollection<int> scenes)
    {
        if (!expectCache.TryGetValue(questId, out var all))
        {
            var list = new List<StorySceneExpect>();
            var path = Path.Combine(Directory, "..", "scenes", questId + ".json");
            if (File.Exists(path))
                try
                {
                    using var document = JsonDocument.Parse(File.ReadAllBytes(path));
                    foreach (var scene in document.RootElement.GetProperty("scenes").EnumerateArray())
                        foreach (var call in scene.GetProperty("steps").EnumerateArray())
                            if (call.TryGetProperty("id", out var id) && id.ValueKind == JsonValueKind.Number && InputMethods.Contains(Str(call, "method")))
                                list.Add(new(Int(scene, "scene"), id.GetInt32(), Str(call, "method"),
                                    Str(call, "method") is "Menu" or "PointMenu" && call.TryGetProperty("args", out var args) ? Math.Max(0, args.GetArrayLength() - 1) : 0));
                }
                catch (Exception error) when (error is JsonException or KeyNotFoundException or InvalidOperationException) { }
            expectCache[questId] = all = list;
        }
        return all.Where(e => scenes.Contains(e.Scene)).ToArray();
    }

    /// <summary>Default optional reward: an item usable by the current job (known equipment), else the first option.</summary>
    public static StoryItem? DefaultOption(SkillCatalog catalog, Career career, StoryQuest quest)
    {
        if (quest.OptionalItems.Count == 0) return null;
        if (career.Story.RewardChoices.TryGetValue(quest.Id, out var chosen) && quest.OptionalItems.FirstOrDefault(i => i.ItemId == chosen) is { } pick)
            return pick;
        return quest.OptionalItems.FirstOrDefault(i => catalog.NativeItems.Any(n => n.SourceItemId == i.ItemId && n.Slot != null &&
                   (n.AllowedJobs.Contains(career.SelectedJobId) || n.AllowedJobs.Count == 0)))
               ?? quest.OptionalItems[0];
    }

    /// <summary>Dialogue rows of a quest, read from its file on demand (verbatim local text; dynamic macros shown as 〔…〕).</summary>
    public object Dialogue(int questId)
    {
        var quest = quests.GetValueOrDefault(questId) ?? throw new RuleException("story-unknown-quest", "Unknown quest.");
        using var document = JsonDocument.Parse(File.ReadAllBytes(quest.File));
        var text = document.RootElement.GetProperty("text");
        StoryLine[] Rows(string key) => text.TryGetProperty(key, out var rows)
            ? rows.EnumerateArray().Select(r => new StoryLine(Str(r, "key"), Str(r, "text"))).ToArray() : [];
        return new { questId, sheet = quest.TextSheet, source = "local TC quest text sheet " + quest.TextSheet,
            ordering = "row order of the sheet; the order inside a talk and choice outcomes are not in local data",
            journal = Rows("journal"), todo = Rows("todo"), dialogue = Rows("dialogue"), system = Rows("system"),
            cutscenes = quest.Cutscenes, skippable = true };
    }
}

public sealed partial class RunService
{
    private Career StoryCareer(SaveState state, Operation operation)
    {
        var career = Own(state, operation);
        RequireOutsideRunOrField(state, career);
        return career;
    }

    /// <summary>Accept at the issuer's original Level placement (the server passes the authoritative position).</summary>
    public CharacterView StoryAccept(Operation operation, StoryBook book, int questId, int territory, double x, double y, double z) =>
        store.Mutate(operation, new { kind = "story-accept", operation.CharacterId, questId, territory, x, y, z }, state =>
        {
            var career = StoryCareer(state, operation);
            AcceptStory(book, career, questId, territory, x, y, z);
            return View(state, career);
        });

    private void AcceptStory(StoryBook book, Career career, int questId, int territory, double x, double y, double z)
    {
        var quest = book.Candidates(career).FirstOrDefault(q => q.Id == questId)
            ?? throw new RuleException("story-not-available", "此任務目前無法接取。");
        if (quest.Blocked is not null) throw new RuleException("story-blocked", quest.Blocked);
        if (Level(career, career.SelectedJobId) < quest.Level) throw new RuleException("story-level-required", $"需要等級 {quest.Level}。");
        if (!StoryBook.Reach(quest.Issuer.Where, territory, x, y, z, StoryBook.ReachRange))
            throw new RuleException("story-issuer-not-in-reach", "請走到委託人身邊。");
        career.Story.Active[quest.Id] = new StoryQuestState();
        RecordStory(career, "accept", quest, null, []);
    }

    private static void RecordStory(Career career, string kind, StoryQuest quest, StoryStep? step, IReadOnlyList<string> grants)
    {
        var story = career.Story;
        var journal = kind == "accept" ? quest.Journal.FirstOrDefault()?.Key : kind == "turn-in" ? quest.Journal.LastOrDefault()?.Key : null;
        story.Recent.Add(new(++story.EventSequence, kind, quest.Id, quest.Name, step?.TodoIndex ?? -1, step?.TodoKey ?? "", step?.Text ?? quest.Name,
            journal, kind is "accept" or "turn-in" ? quest.Cutscenes : [], grants));
        if (story.Recent.Count > StoryProgress.RecentLimit) story.Recent.RemoveRange(0, story.Recent.Count - StoryProgress.RecentLimit);
    }

    /// <summary>Apply one arrival event (part of a step, or the turn-in). Idempotent per operation; re-checks reach and order.</summary>
    public CharacterView StoryArrive(Operation operation, StoryBook book, StoryEvent arrival, int territory, double x, double y, double z) =>
        store.Mutate(operation, new { kind = "story-arrive", operation.CharacterId, arrival.QuestId, arrival.Key, territory, x, y, z }, state =>
        {
            var career = StoryCareer(state, operation);
            var current = book.Arrivals(career, territory, x, y, z).FirstOrDefault(e => e.QuestId == arrival.QuestId && e.Key == arrival.Key)
                ?? throw new RuleException("story-not-in-reach", "目標不在範圍內。");
            ApplyArrival(book, career, current, territory, x, y, z);
            return View(state, career);
        });

    /// <summary>One interaction at a target: completes every reachable part for it, turns in, and accepts what that NPC issues.</summary>
    public CharacterView StoryInteract(Operation operation, StoryBook book, int targetId, int territory, double x, double y, double z) =>
        store.Mutate(operation, new { kind = "story-interact", operation.CharacterId, targetId, territory, x, y, z }, state =>
        {
            var career = StoryCareer(state, operation);
            var any = false;
            for (var guard = 0; guard < 16; guard++)
            {
                var next = book.Arrivals(career, territory, x, y, z).FirstOrDefault(e => e.TargetId == targetId);
                if (next is null) break;
                ApplyArrival(book, career, next, territory, x, y, z);
                any = true;
            }
            var offer = book.Candidates(career).FirstOrDefault(q => q.Blocked is null && q.Issuer.Id == targetId &&
                StoryBook.Reach(q.Issuer.Where, territory, x, y, z, StoryBook.ReachRange) && Level(career, career.SelectedJobId) >= q.Level);
            if (offer is not null) { AcceptStory(book, career, offer.Id, territory, x, y, z); any = true; }
            if (!any) throw new RuleException("story-nothing-here", "這裡沒有可進行的任務目標。");
            return View(state, career);
        });

    private void ApplyArrival(StoryBook book, Career career, StoryEvent arrival, int territory, double x, double y, double z)
    {
        var quest = book.Quests[arrival.QuestId];
        var progress = career.Story.Active[arrival.QuestId];
        var step = quest.Steps.Single(s => s.TodoIndex == arrival.TodoIndex);
        progress.Done.Add($"t{step.TodoIndex}:{arrival.TargetId}");
        if (step.Targets.All(t => progress.Done.Contains($"t{step.TodoIndex}:{t.Id}"))) progress.Done.Add("t" + step.TodoIndex);
        RecordStory(career, "step", quest, step, []);
        if (step.Type == "attune") career.UnlockFlags.Add("aetheryte." + arrival.TargetId);
        if (StoryBook.CurrentSeq(quest, progress) != -1) return;
        TurnInStory(book, career, quest);
        // Chain: when the NPC just reported to issues the next quest, it is offered and accepted in the same conversation.
        var chained = book.Candidates(career).FirstOrDefault(q => q.Blocked is null && q.Issuer.Id == arrival.TargetId &&
            Level(career, career.SelectedJobId) >= q.Level && StoryBook.Reach(q.Issuer.Where, territory, x, y, z, StoryBook.ReachRange));
        if (chained is not null)
        {
            career.Story.Active[chained.Id] = new StoryQuestState();
            RecordStory(career, "accept", chained, null, []);
        }
    }

    /// <summary>Open an npc-interact (replaces an unanswered one). Talking switches the career to interaction mode.</summary>
    public CharacterView StoryOpenInteraction(Operation operation, StoryPendingInteraction pending) =>
        store.Mutate(operation, new { kind = "npc-interact", operation.CharacterId, pending.InstanceId, interaction = pending.Kind, pending.QuestId, pending.Token }, state =>
        {
            var career = StoryCareer(state, operation);
            career.Story.Pending = pending;
            career.Story.Interactive = true;
            return View(state, career);
        });

    /// <summary>Applied list of an answered token, or null.</summary>
    public IReadOnlyList<StoryAppliedView>? StoryResolved(string ownerId, string characterId, string token) =>
        GetCharacter(ownerId, characterId).Career.Story.Resolved.FirstOrDefault(r => r.Token == token)?.Applied;

    /// <summary>
    /// scene-result: the client's answers (QuestOffer / QuestReward true/false or a reward item id; skipped = the default
    /// answer, the no-chore rule) decide what the open interaction applies. Reach is re-evaluated at the NPC placement.
    /// </summary>
    public CharacterView StorySceneResult(Operation operation, StoryBook book, string token, IReadOnlyDictionary<string, JsonElement> answers,
        bool skipped, IReadOnlyList<StoryAppliedView>? external = null) =>
        store.Mutate(operation, new { kind = "scene-result", operation.CharacterId, token, answers = answers.ToDictionary(a => a.Key, a => a.Value.ToString()), skipped }, state =>
        {
            var career = StoryCareer(state, operation);
            var pending = career.Story.Pending is { } p && p.Token == token ? p
                : throw new RuleException("interaction-unknown-token", "沒有進行中的這段對話。");
            var applied = new List<StoryAppliedView>();
            JsonElement? Answer(string method) => answers.TryGetValue(method, out var v) ? v : null;
            bool Yes(string method) => Answer(method) is not { } v || v.ValueKind != JsonValueKind.False; // missing or skipped = yes
            var (territory, x, y, z) = (pending.Territory, pending.X, pending.Y, pending.Z);
            void Parts()
            {
                for (var guard = 0; guard < 16; guard++)
                {
                    var next = book.Arrivals(career, territory, x, y, z).FirstOrDefault(e => e.TargetId == pending.NpcId);
                    if (next is null) break;
                    var before = career.MainScenario.CompletedQuestIds.Count;
                    var activeBefore = career.Story.Active.Keys.ToHashSet();
                    ApplyArrival(book, career, next, territory, x, y, z);
                    applied.Add(new(career.MainScenario.CompletedQuestIds.Count > before ? "turn-in" : "step", next.QuestId, next.TodoIndex));
                    foreach (var chained in career.Story.Active.Keys.Where(k => !activeBefore.Contains(k))) applied.Add(new("accept", chained, null));
                }
            }
            void Battle()
            {
                if (!Yes("YesNoQuestBattle")) { applied.Add(new("quest-battle-declined", pending.QuestId, pending.TodoIndex)); return; }
                applied.Add(book.BattleAt(career, pending.NpcId, territory, x, y, z) is { } b
                    ? new("quest-battle-start", b.Quest.Id, b.Step.TodoIndex)
                    : new("quest-battle-unavailable", pending.QuestId, pending.TodoIndex));
            }
            switch (pending.Kind)
            {
                case "quest-accept":
                    if (Yes("QuestOffer")) { AcceptStory(book, career, pending.QuestId!.Value, territory, x, y, z); applied.Add(new("accept", pending.QuestId, null)); }
                    else applied.Add(new("declined", pending.QuestId, null));
                    break;
                case "quest-step":
                    // The talk part completes first; a YesNoQuestBattle in the same scenes then launches the battle step it leads to.
                    Parts();
                    if (Answer("YesNoQuestBattle") is not null || pending.Expects.Any(e => e.Method == "YesNoQuestBattle")) Battle();
                    break;
                case "quest-battle":
                    Battle();
                    break;
                case "quest-turn-in":
                    if (Answer("QuestReward") is { ValueKind: JsonValueKind.Number } item && item.TryGetInt32(out var itemId) &&
                        book.Quests.TryGetValue(pending.QuestId!.Value, out var rewarded) && rewarded.OptionalItems.Any(i => i.ItemId == itemId))
                        career.Story.RewardChoices[rewarded.Id] = itemId;
                    if (Yes("QuestReward")) Parts();
                    else applied.Add(new("declined", pending.QuestId, pending.TodoIndex));
                    break;
            }
            if (external is not null) applied.AddRange(external);
            if (applied.Count == 0) applied.Add(new("nothing", pending.QuestId, pending.TodoIndex));
            career.Story.Pending = null;
            career.Story.Resolved.Add(new(token, applied));
            if (career.Story.Resolved.Count > StoryProgress.ResolvedLimit) career.Story.Resolved.RemoveRange(0, career.Story.Resolved.Count - StoryProgress.ResolvedLimit);
            return View(state, career);
        });

    public CharacterView StoryCancelInteraction(Operation operation, string token) =>
        store.Mutate(operation, new { kind = "cancel-interaction", operation.CharacterId, token }, state =>
        {
            var career = Own(state, operation);
            if (career.Story.Pending?.Token == token) career.Story.Pending = null;
            return View(state, career);
        });

    /// <summary>Count a field kill for every active defeat step of the current sequence bound to this BNpcName in this territory.</summary>
    public CharacterView? StoryKill(Operation operation, StoryBook book, int territory, int bnpcNameId)
    {
        var view = GetCharacter(operation.OwnerId, operation.CharacterId);
        if (!StoryKillMatches(book, view.Career, territory, bnpcNameId)) return null;
        return store.Mutate(operation, new { kind = "story-kill", operation.CharacterId, territory, bnpcNameId }, state =>
        {
            var career = Own(state, operation);
            foreach (var (questId, progress) in career.Story.Active.ToArray())
            {
                var quest = book.Quests[questId];
                var seq = StoryBook.CurrentSeq(quest, progress);
                foreach (var step in quest.Steps.Where(s => s.Seq == seq && s.Type == "defeat" && s.Blocked is null &&
                             s.Counts(bnpcNameId) && s.Targets.FirstOrDefault()?.Where?.TerritoryId == territory && !StoryBook.StepDone(s, progress)))
                {
                    progress.Kills[step.TodoIndex] = progress.Kills.GetValueOrDefault(step.TodoIndex) + 1;
                    RecordStory(career, "kill", quest, step, []);
                }
                if (StoryBook.CurrentSeq(quest, progress) == -1) TurnInStory(book, career, quest);
            }
            return View(state, career);
        });
    }

    public static bool StoryKillMatches(StoryBook book, Career career, int territory, int bnpcNameId) =>
        career.Story.Active.Any(entry => book.Quests.TryGetValue(entry.Key, out var quest) &&
            quest.Steps.Any(s => s.Seq == StoryBook.CurrentSeq(quest, entry.Value) && s.Type == "defeat" && s.Blocked is null &&
                s.Counts(bnpcNameId) && s.Targets.FirstOrDefault()?.Where?.TerritoryId == territory && !StoryBook.StepDone(s, entry.Value)));

    public CharacterView StoryRewardChoice(Operation operation, StoryBook book, int questId, int itemId) =>
        store.Mutate(operation, new { kind = "story-reward", operation.CharacterId, questId, itemId }, state =>
        {
            var career = Own(state, operation);
            var quest = book.Quests.GetValueOrDefault(questId) ?? throw new RuleException("story-unknown-quest", "Unknown quest.");
            if (career.MainScenario.CompletedQuestIds.Contains(questId)) throw new RuleException("story-already-turned-in", "已經交付。");
            if (quest.OptionalItems.All(i => i.ItemId != itemId)) throw new RuleException("story-invalid-reward", "無效的報酬選項。");
            career.Story.RewardChoices[questId] = itemId;
            return View(state, career);
        });

    private void TurnInStory(StoryBook book, Career career, StoryQuest quest)
    {
        career.Story.Active.Remove(quest.Id);
        career.MainScenario.CompletedQuestIds.Add(quest.Id);
        career.UnlockFlags.Add("msq." + quest.Id);
        if (career.MainScenario.ActiveQuestId == quest.Id) { career.MainScenario.ActiveQuestId = null; career.MainScenario.RouteClearsAtAcceptance = 0; }
        // The milestone campaign's quest-rewards.json entry must not be granted again for the same quest.
        career.RewardedQuestIds.Add(quest.Id);
        career.Gil = checked(career.Gil + quest.Gil);
        var granted = new List<string>();
        void Give(StoryItem item)
        {
            var key = "item." + item.ItemId;
            if (catalog.NativeItems.Any(n => n.Id == key)) ReceiveItem(career, new ItemGrant(key, item.Count));
            else career.Inventory[key] = checked(career.Inventory.GetValueOrDefault(key) + item.Count);
            granted.Add($"{key}x{item.Count}");
        }
        foreach (var item in quest.Items) Give(item);
        if (StoryBook.DefaultOption(catalog, career, quest) is { } option) Give(option);
        var job = career.SelectedJobId;
        AddCareerExperience(career, job, quest.Experience);
        foreach (var unlock in quest.Unlocks) career.UnlockFlags.Add("story." + unlock);
        career.Story.TurnIns[quest.Id] = new(quest.Gil, quest.Experience, job, granted, quest.Unlocks);
        RecordStory(career, "turn-in", quest, null, granted.Prepend($"gil x{quest.Gil}").Prepend($"exp x{quest.Experience}").ToArray());
    }
}

public sealed partial class RunService
{
    /// <summary>
    /// Checks only: put a quest into the active list with the given parts already done (labelled "seeded" wherever used), so the
    /// step after them (e.g. an adapted battle launched at an area marker) can be exercised without walking the earlier ToDos.
    /// </summary>
    public CharacterView SeedStoryActive(Operation operation, int questId, IEnumerable<string> done) => store.Mutate(operation,
        new { kind = "story-seed-active", operation.CharacterId, questId, done = done.ToArray() }, state =>
        {
            var career = Own(state, operation);
            var progress = new StoryQuestState();
            foreach (var part in done) progress.Done.Add(part);
            career.Story.Active[questId] = progress;
            return View(state, career);
        });

    /// <summary>All careers (read-only audit of a save, e.g. a copy of the real save in the checks).</summary>
    public IReadOnlyList<Career> ListAllCareers() => store.Read(state => state.Careers.Values.ToList());

    /// <summary>
    /// Checks only: record a main scenario quest as completed without playing it (labelled "seeded" wherever used), so a
    /// later quest's own runtime path can be exercised. Grants nothing.
    /// </summary>
    public CharacterView SeedStoryCompletion(Operation operation, int questId) => store.Mutate(operation,
        new { kind = "story-seed-completion", operation.CharacterId, questId }, state =>
        {
            var career = Own(state, operation);
            career.MainScenario.CompletedQuestIds.Add(questId);
            career.RewardedQuestIds.Add(questId);
            return View(state, career);
        });
}
