using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace Reimagined.Runs;

// The reviewed catalogue is a strict subset of deterministic tasks. A missing or changed
// file disables this activity. Updating tasks requires rechecking prices and active contracts.
public sealed class RetainerActivityCatalog
{
    public const string DataPath = "data/original-client/e27-sys-retainers/ventures.json";
    public const int Token = 21072;
    private const string ReviewedSha256 = "01E2A517CB2E6892D42D049799D1DFA84FF193D758D2D00C1D03CF208BD64A85";

    public sealed record Venture(int Id, int Category, int Level, int ItemLevel, int Gathering, int Cost,
        int MaxMinutes, int Experience, int Item, string Name, int GatheringLog, int FishingLog);

    private readonly SortedDictionary<int, Venture> tasks = [];
    private readonly Dictionary<int, int[]> quantities = [];
    private readonly Dictionary<int, HashSet<int>> jobs = [];
    public int Count => tasks.Count;
    public Venture? Find(int task) => tasks.GetValueOrDefault(task);
    internal bool Eligible(Venture task, RetainerQualifications worker) =>
        jobs[task.Category].Contains(worker.ClassJob) && worker.Level >= task.Level &&
        worker.ItemLevel >= task.ItemLevel && worker.Gathering >= task.Gathering;
    internal int[] Offers(RetainerQualifications worker) =>
        tasks.Values.Where(t => Eligible(t, worker) && t.FishingLog == 0 && t.GatheringLog == 0)
             .Select(t => t.Id).ToArray();

    internal int Quantity(Venture task, int tier) =>
        tier is < 0 or > 4 ? throw new RuleException("retainer-tier", "invalid yield tier") : quantities[task.Id][tier];

    private RetainerActivityCatalog() { }

    public static RetainerActivityCatalog Load(string project)
    {
        var raw = File.ReadAllText(Path.Combine(project, DataPath)).Replace("\r\n", "\n");
        if (Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(raw))) != ReviewedSha256)
            throw new InvalidDataException("unreviewed retainer task catalogue");
        using var doc = JsonDocument.Parse(raw);
        var root = doc.RootElement;
        if (root.GetProperty("schema").GetString() != "e27-sys-retainers/1/ventures" ||
            root.GetProperty("ventureItem").GetProperty("id").GetInt32() != Token)
            throw new InvalidDataException("retainer catalogue schema");
        var rows = root.GetProperty("tasks").EnumerateArray().ToDictionary(r => r[0].GetInt32());
        var normal = root.GetProperty("normal").EnumerateArray().ToDictionary(r => r[0].GetInt32());
        var result = new RetainerActivityCatalog();
        foreach (var cat in root.GetProperty("categories").EnumerateObject())
            result.jobs.Add(int.Parse(cat.Name), cat.Value.GetProperty("classJobs").EnumerateArray().Select(j => j.GetInt32()).ToHashSet());
        foreach (var entry in root.GetProperty("openTasks").EnumerateArray())
        {
            var id = entry.GetInt32();
            var row = rows[id];
            int Col(int i) => row[i].GetInt32();
            if (id < 1 || row[1].GetBoolean() || Col(4) != 0 || Col(10) != 0 || Col(11) != 0 || Col(13) != 0 ||
                Col(6) <= 0 || Col(7) <= 0 || !normal.TryGetValue(Col(14), out var reward))
                throw new InvalidDataException("unresolved venture");
            int item = reward[1].GetInt32();
            var counts = reward.EnumerateArray().Skip(2).Take(5).Select(n => n.GetInt32()).ToArray();
            var name = root.GetProperty("items").GetProperty(item.ToString()).GetString();
            if (string.IsNullOrEmpty(name) || item <= 19 || counts.Length != 5 || counts.Any(n => n <= 0))
                throw new InvalidDataException("unresolved venture yield");
            result.tasks.Add(id, new Venture(id, Col(2), Col(3), Col(9), Col(12), Col(6), Col(7), Col(8),
                item, name, reward[7].GetInt32(), reward[8].GetInt32()));
            result.quantities.Add(id, counts);
        }
        return result;
    }
}
