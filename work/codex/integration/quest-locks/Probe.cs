using System.Text.Json;
using Reimagined.Runs;

// No character, bridge, network or game process is created by this probe.
try
{
    foreach (var key in Environment.GetEnvironmentVariables().Keys.OfType<string>()
             .Where(k => k.StartsWith("OF_", StringComparison.OrdinalIgnoreCase)).ToList())
        Environment.SetEnvironmentVariable(key, null);
    var output = new DirectoryInfo(AppContext.BaseDirectory).Parent!.Parent!.Parent!;
    if (output.Name != ".artifacts" || output.Parent?.Name != "quest-locks")
        throw new InvalidOperationException("Run via verify.py");
    var root = Path.GetFullPath(Path.Combine(output.Parent.FullName, "../../../.."));
    var data = Path.Combine(root, "data", "original-client", "quests");
    var playable = Path.Combine(data, "playable.json");
    var definitions = Path.Combine(data, "definitions-e25d.json");
    var baseline = QuestCatalog.Load(playable);
    var reachable = baseline.Quests.Keys.Where(baseline.Reachable).Order().ToArray();

    // Turn on the existing generic capabilities, without enabling a trial or changing rewards.
    foreach (var (key, value) in new[] {
        ("OF_QUEST_LOCK_INTERIM", "0"), ("OF_QUEST_ALLOW_HANDOVER", "1"), ("OF_QUEST_VARS", "1"),
        ("OF_QB_PROMPT", "1"), ("OF_DUTY", "1"), ("OF_QUEST_BATTLE", "instance"),
        ("OF_SCENES_NEW", "1"), ("OF_EVENT_ABORT", "1") })
        Environment.SetEnvironmentVariable(key, value);
    var live = QuestCatalog.Load(playable);
    var rejected = new SortedDictionary<int,string>();
    var review = QuestCatalog.LoadStationReview(definitions, (id, why) => rejected.Add(id, why), true);
    var combined = new QuestCatalog(live.Quests.Values.Concat(review.Quests.Values.Where(q => live.Find(q.Id) is null)),
                                    live.Aliases.ToDictionary(k => k.Key, k => k.Value.ToHashSet()))
        { Battles = live.Battles };
    // Keep the held rows isolated. Only the offline parser sees this private input.
    var candidates = new List<JsonElement>();
    foreach (var (id, folder) in new[] {
        (65991, "e27-gap-data-4"), (65993, "e27-gap-data-6"), (65855, "e27-blk-msq-missing"),
        (66611, "e27-blk-msq-missing"), (66617, "e27-blk-msq-missing"), (66629, "e27-blk-msq-missing") })
    {
        if (live.Find(id) != null) throw new InvalidOperationException($"Already registered {id}");
        using var doc = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(data, folder, $"{id}.json")));
        var candidate = doc.RootElement.TryGetProperty("definition", out var alt) ? alt : doc.RootElement;
        if (candidate.GetProperty("questId").GetInt32() != id) throw new InvalidDataException($"Candidate id {id}");
        candidates.Add(candidate.Clone());
    }
    var privatePath = Path.Combine(output.FullName, "candidate-input.json");
    File.WriteAllBytes(privatePath, JsonSerializer.SerializeToUtf8Bytes(new { quests = candidates }));
    var side = QuestCatalog.LoadStationReview(privatePath, (id, why) =>
        throw new InvalidDataException($"Rejected candidate {id}: {why}"), true);
    var replacement = new QuestCatalog(combined.Quests.Values.Where(q => side.Find(q.Id) is null).Concat(side.Quests.Values),
                                       live.Aliases.ToDictionary(k => k.Key, k => k.Value.ToHashSet()))
        { Battles = live.Battles };
    // Link current definitions to real abilities, including additional kits, not draft notes.
    Environment.SetEnvironmentVariable("OF_E28_KITS", "MNK");
    foreach (var key in new[] { "OF_E28_KIT_WAR", "OF_E28_BLM_KIT", "OF_E28_WHM_KIT", "OF_ROLE_ACTIONS" })
        Environment.SetEnvironmentVariable(key, "1");
    var jobs = Path.Combine(root, "data", "jobs");
    var skills = JobData.LoadManifest(jobs);
    if (!E28BlmKit.Apply(skills, jobs) || !E28WhmKit.Apply(skills, jobs) || !skills.RoleActionsLoaded)
        throw new InvalidOperationException("Host skill overlays unavailable");
    var audit = new {
        reconsidered = replacement.Quests.Keys.Where(replacement.Reachable).Order(),
        candidates = side.Quests.Values.OrderBy(q => q.Id).Select(q => new {
            id = q.Id,
            unserved = q.Capabilities.Where(c => !replacement.ServedFor(q,c)).Order(),
            events = q.Steps.SelectMany(s => s.Kills.Where(k => k.IsEventEnemy).Select(k => k.EventLevelRow))
        }),
        skills = skills.Abilities.Where(a => a.RequiredQuestId > 0).Select(a => new {
            quest = a.RequiredQuestId, ability = a.Id, actions = a.SourceActionIds
        }),
        traits = skills.Kits.Values.SelectMany(k => k.Traits)
            .Where(t => t.RequiredQuestId > 0).Select(t => t.RequiredQuestId).Distinct().Order(),
        reachable, active = live.Quests.Keys.Where(live.Reachable).Order(),
        bindings = live.Battles.ByQuest.ToDictionary(k => k.Key, k => k.Value.QuestBattleId),
        rejected, reviewAccepted = review.Quests.Keys.Order(),
        rows = combined.Quests.Values.OrderBy(q=>q.Id).Select(q => new {
            id = q.Id, registered = live.Find(q.Id) != null, prior = q.Previous, join = q.PreviousJoin,
            unserved = q.Capabilities.Where(c => !combined.ServedFor(q,c)).Order(),
            possible = combined.Reachable(q.Id), battles = q.QuestBattleIds,
            events = q.Steps.SelectMany(s => s.Kills.Where(k => k.IsEventEnemy)
                .Select(k => new { seq = s.Seq, level = k.EventLevelRow }))
        })
    };
    File.WriteAllText(Path.Combine(output.FullName, "review.json"), JsonSerializer.Serialize(audit));
    Console.WriteLine($"PASS definitions {review.Quests.Count} accepted / {rejected.Count} rejected by station review");
    return 0;
}
catch (Exception e)
{
    Console.Error.WriteLine($"FAIL {e.GetType().Name}: {e.Message}");
    return 1;
}
