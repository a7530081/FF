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
    var stages = new (string Name, int[] Trials, string[] Flags)[]
    {
        ("titan", [66393], ["DUTY_TITAN_TRIAL"]),
        ("aftermath", [66053,66412], []),
        ("highlands", [66054,66422,66425,66426,66446,66447], []),
        ("vigil", [66448,66463,66475,66476,66477,66488], ["QB60","QB61","DUTY_VIGIL_TRIAL"]),
        ("return", [66492], []),
        ("campfire", [66503,69406], ["QB86"]),
        ("wind", [66055], ["DUTY_GARUDA_TRIAL", "SPARK_REPORT"]),
        ("breakout", [66517,66518,66519,66522,66537,66538,69407], ["QB62"]),
        ("council", [66540,66541,66057,66058], ["QB63","QB64","QB65","WORKSHOP_TRIAL"])
    };
    var parts = (profile ?? "").Split('-', 2);
    int phase = parts.Length == 2 ? Array.FindIndex(stages, x => x.Name == parts[1]) : -1;
    if (phase >= 0)
    {
        var baseCount = parts[0] switch
        {
            "uldah" => 53, "gridania" => 56, "limsa" => 57,
            _ => throw new InvalidDataException("unknown city")
        };
        Require(requested.Count == baseCount + stages.Take(phase + 1).Sum(x => x.Trials.Length)
            && requested.Contains(66392), "trial quantity");
        for (int n = 0; n < stages.Length; n++)
        {
            foreach (var id in stages[n].Trials)
                Require(requested.Contains(id) == (n <= phase), $"trial selection {id}");
            foreach (var flag in stages[n].Flags)
                Require((Environment.GetEnvironmentVariable("OF_" + flag) == "1") == (n <= phase), $"gate {flag}");
        }
        Require(!new[] {69403,66414,66511,66056,66514,66516,66520,70057}.Any(requested.Contains), "non-trial selection");
    }
    else Require(requested.Count is >=17 and <=48, "trial quantity");
    var merged = QuestTrial.Resolve(original, root, scratch, requested, _ => {});
    Require(merged != original, "unchanged source");
    var cat = QuestCatalog.LoadTrial(merged, original);
    Require(cat.Quests.Values.Where(q => q.IsTrial).Select(q => q.Id).Order().SequenceEqual(requested.Order()), "registration mismatch");
    foreach (var (id, seq, qb) in new[] {(66503,3,86),(66519,2,62),(66540,2,63),(66541,10,64),(66057,5,65)})
        if (requested.Contains(id))
            Require(cat.Find(id)?.Steps.Where(x => x.QuestBattleId > 0).Select(x => (x.Seq,x.QuestBattleId))
                .SequenceEqual(new[] {(seq,qb)}) == true, $"battle stage {id}");
    if (requested.Contains(66055))
        Require(cat.Find(66055)?.Steps.Where(x => x.DutyClearCfcId > 0).Select(x => (x.Seq,x.DutyClearCfcId))
            .SequenceEqual(new[] {(2,(int?)58)}) == true, "wind duty stage");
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
