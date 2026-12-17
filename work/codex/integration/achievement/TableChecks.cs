using System.Text.Json;
using Reimagined.Runs;

if (args.Length != 2) throw new ArgumentException("Expected project and private fixture.");
var table = new AchievementRules(args[0]);
var actor = new Career { ClientAchievements = new() };
var expected = new SortedSet<int>();
var samples = JsonSerializer.Deserialize<Cases>(File.ReadAllText(args[1]), new JsonSerializerOptions(JsonSerializerDefaults.Web))
    ?? throw new InvalidDataException("Empty oracle.");
foreach (var item in samples.Trials)
{
    switch (item.Kind)
    {
        case "kill":
            actor.ClientAchievements.Defeats = item.Key - 1;
            if (!table.Defeat(actor)) throw new InvalidDataException("Unrecorded defeat.");
            break;
        case "classjob-level": table.Level(actor, item.Key, item.Level); break;
        case "quest-complete": table.Quest(actor, item.Key); break;
        default: throw new InvalidDataException("Unexpected event.");
    }
    expected.UnionWith(item.Earned);
    var view = table.View(actor);
    if (!expected.SetEquals(view.Earned) || view.Points != item.Points)
        throw new InvalidDataException($"Achievement parity mismatch at {item.Kind}/{item.Key}/{item.Level}.");
}
var final = table.View(actor);
if (!final.Titles.SequenceEqual(samples.Titles) ||
    !final.Pending.SequenceEqual(samples.Pending.Select(p => new AchievementItemCandidate(p[0], p[1]))))
    throw new InvalidDataException("Title or item eligibility mismatch.");
Console.WriteLine($"E27 parity {samples.Trials.Length} events / {final.Earned.Length} rule outcomes / {final.Points} points / {final.Titles.Length} titles / {final.Pending.Length} pending.");

var catalog = JobData.LoadManifest(Path.Combine(args[0], "data/jobs"));
var live = QuestCatalog.Load(Path.Combine(args[0], "data/original-client/quests/playable.json"));
var mapped = new Career();
var tracks = catalog.Jobs.Select(j => catalog.ProgressionTrack(j.Id)).Distinct().Select(catalog.Job)
    .Where(j => j.SourceClassJobId > 0).ToList();
foreach (var job in tracks)
    for (int level = 2; level <= 100; level++) table.Level(mapped, job.SourceClassJobId, level);
var jobs = table.View(mapped).Earned.Length;
var matches = new List<int>();
foreach (var q in live.Quests.Values.Where(q => !q.IsTrial))
{
    var before = mapped.ClientAchievements?.Earned.Count;
    table.Quest(mapped, q.Id);
    if (mapped.ClientAchievements?.Earned.Count != before) matches.Add(q.Id);
}
Console.WriteLine($"Base source overlap only: {jobs} level rows and {matches.Count} quest IDs [{string.Join(",", matches.Order())}].");
return 0;

record Trial(string Kind, int Key, int Level, int[] Earned, int Points);
record Cases(Trial[] Trials, int[] Titles, int[][] Pending);
