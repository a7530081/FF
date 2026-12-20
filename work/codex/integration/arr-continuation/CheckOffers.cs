using System.Text.Json;
using Reimagined.OriginalFront;
using Reimagined.Runs;

// No Bridge, sockets, player store or movement. Test only the catalogue
// parser, prerequisite, job, level and exclusion rules on synthetic inputs.
try
{
    void Require(bool ok, string where)
    {
        if (!ok) throw new InvalidDataException(where);
    }
    var root = Directory.GetCurrentDirectory();
    var original = Path.Combine(root, "data", "original-client", "quests", "playable.json");
    var scratch = Path.Combine(root, "work", "e27", "suite", "arr-continuation", "checks", Guid.NewGuid().ToString("N"));
    Require(File.Exists(original) && !Directory.Exists(scratch), "catalogue or scratch");
    Require(Environment.GetEnvironmentVariable("OF_QUEST_LOCK_INTERIM") == "0", "no temporary skill grants");
    var requested = QuestTrial.FromEnvironment();
    var profile = Environment.GetEnvironmentVariable("OF_ARR_PROFILE");
    var returning = profile?.EndsWith("-return", StringComparison.Ordinal) == true;
    var vigil = returning || profile?.EndsWith("-vigil", StringComparison.Ordinal) == true;
    var highlands = vigil || profile?.EndsWith("-highlands", StringComparison.Ordinal) == true;
    var aftermath = highlands || profile?.EndsWith("-aftermath", StringComparison.Ordinal) == true;
    var titanCount = profile switch
    {
        "uldah-titan" => 54, "gridania-titan" => 57, "limsa-titan" => 58,
        "uldah-aftermath" => 56, "gridania-aftermath" => 59, "limsa-aftermath" => 60,
        "uldah-highlands" => 62, "gridania-highlands" => 65, "limsa-highlands" => 66,
        "uldah-vigil" => 68, "gridania-vigil" => 71, "limsa-vigil" => 72,
        "uldah-return" => 69, "gridania-return" => 72, "limsa-return" => 73,
        _ => 0
    };
    Require(requested.Contains(66492) == returning, "return trial selection");
    if (vigil) Require(new[] {66448,66463,66475,66476,66477,66488}.All(requested.Contains), "vigil trial selection");
    if (highlands) Require(new[] {66054,66422,66425,66426,66446,66447}.All(requested.Contains) &&
        requested.Contains(66448) == vigil, "highlands trial selection");
    if (aftermath) Require(requested.Contains(66053) && requested.Contains(66412) &&
        !requested.Contains(69403) && !requested.Contains(66414), "aftermath trial selection");
    Require(titanCount == 0 ? requested.Count is >=17 and <=48 :
        requested.Count == titanCount && requested.Contains(66393) && requested.Contains(66392), "trial quantity");
    var merged = QuestTrial.Resolve(original, root, scratch, requested, _ => {});
    Require(merged != original, "unchanged source");
    var cat = QuestCatalog.LoadTrial(merged, original);
    Require(cat.Quests.Values.Where(q => q.IsTrial).Select(q => q.Id).Order().SequenceEqual(requested.Order()), "registration mismatch");
    var tools = Environment.GetEnvironmentVariable("OF_LIMSA_TOOLS") == "1";
    Require(tools == requested.Contains(65643), "unexpected starter-rule overlay");
    Require(cat.Find(66004)?.Step(1)?.Kills is { Count: 2 } kills &&
        kills.All(k => k.Qty == (tools ? 3 : 2)), "wrong starter hand-in count");
    var rules = new QuestRules(cat);
    using var paths = JsonDocument.Parse(Console.In.ReadToEnd());
    var total = 0;
    var negative = 0;
    var count = 0;
    foreach (var path in paths.RootElement.EnumerateArray())
    {
        var job = path.GetProperty("job").GetString() ?? "";
        var jobId = QuestCatalog.ClassJobIds[job];
        var seen = new SortedSet<int>();
        foreach (var node in path.GetProperty("quests").EnumerateArray())
        {
            var id = node.GetProperty("id").GetInt32();
            var q = cat.Find(id) ?? throw new InvalidDataException($"missing {id}");
            var level = node.GetProperty("level").GetInt32();
            Require(q.Level == level, $"level drift {id}: rules={q.Level} chain={level}");
            Require(q.PreviousJoin == node.GetProperty("prevJoin").GetString() &&
                q.Previous.SequenceEqual(node.GetProperty("prev").EnumerateArray().Select(x => x.GetInt32())),
                $"prerequisite drift {id}");
            string? Check(int level, IEnumerable<int> prior) => rules.AcceptBlock(
                new ClientQuestLog { Completed = new SortedSet<int>(prior) }, q, job, level, jobId);
            if (Check(q.Level, seen) is { } reason)
                throw new InvalidDataException($"accept {id} {job} {reason}");
            total++;
            if (q.Level > 1)
            {
                Require(Check(q.Level - 1, seen) == "level", $"level {id}");
                negative++;
            }
            foreach (var parent in q.Previous.Where(seen.Contains))
            {
                Require(Check(q.Level, seen.Where(x => x != parent)) == "prerequisite", $"missing parent {id}/{parent}");
                negative++;
            }
            Require(seen.Add(id) && Check(q.Level, seen) == "already-completed", $"duplicate {id}");
            negative++;
            if (id is 66216 or 66217 or 66218)
                foreach (var other in new[] {66216, 66217, 66218}.Where(n => n != id))
                {
                    var alt = cat.Find(other)!;
                    Require(rules.AcceptBlock(new ClientQuestLog { Completed = new(seen) }, alt, job, 50, jobId)
                        == "company-quest-locked", $"company {id}/{other}");
                    negative++;
                }
        }
        count++;
    }
    Require(count > 0 && total > 0, "no checks");
    Console.WriteLine(JsonSerializer.Serialize(new { paths = count, accepted = total, rejected = negative }));
    return 0;
}
catch (Exception ex)
{
    Console.Error.WriteLine($"Offer check failed: {ex.GetType().Name} {ex.Message}");
    return 1;
}
