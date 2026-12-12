using System.Text.Json;
using Reimagined.Runs;

using var config = JsonDocument.Parse(File.ReadAllBytes(args[0]));
var root = config.RootElement;
var jobs = root.GetProperty("jobs").EnumerateObject().ToDictionary(p=>int.Parse(p.Name), p=>p.Value.GetString()!);
var all = root.GetProperty("quests").EnumerateArray().ToDictionary(r=>r.GetProperty("quest").GetInt32());
var stats = new Dictionary<string, Dictionary<string,int>>();
var failures = new List<object>();
var tested = new HashSet<int>();
var sourceResults = new List<object>();
foreach (var source in root.GetProperty("sources").EnumerateArray())
{
    var name = source.GetProperty("name").GetString()!;
    var path = source.GetProperty("path").GetString()!;
    var ids = source.GetProperty("ids").EnumerateArray().Select(x=>x.GetInt32()).ToList();
    var key = name.StartsWith("hw-") ? "hw" : name;
    if (!stats.TryGetValue(key, out var counts)) stats[key] = counts = new();
    void Count(string metric) => counts[metric] = counts.GetValueOrDefault(metric)+1;
    void Test(QuestCatalog catalog, int id)
    {
        var q = catalog.Find(id) ?? throw new InvalidDataException($"Missing specified quest {id}");
        if (!tested.Add(id)) throw new InvalidDataException($"Repeated quest {id}");
        var rules = new QuestRules(catalog);
        var row = all[id];
        var allowed = row.GetProperty("jobs").EnumerateArray().Select(x=>x.GetInt32()).ToHashSet();
        var log = new ClientQuestLog();
        foreach (var p in q.Previous) log.Completed.Add(p);
        void Check(bool ok, string what)
        {
            if (!ok) throw new InvalidDataException($"{name} {id} {what}");
        }
        Count("loaded");
        foreach (var (job, abbr) in jobs)
        {
            var prior = rules.AcceptBlock(log,q,abbr,q.Level,q.StartClassJobId);
            var off = rules.AcceptBlockForNativeJob(log,q,job,abbr,q.Level,q.StartClassJobId);
            var answer = rules.AcceptBlockForNativeJob(log,q,job,abbr,q.Level,q.StartClassJobId,true);
            Check(prior==off, "default changed");
            Check(answer==(allowed.Contains(job)?null:"class"), $"job {job} yielded {answer}");
            Count("pairs");
            Count(answer is null ? "allowed" : "refused");
            if (prior is null && !allowed.Contains(job)) Count("oldFalseAdmissions");
            if (answer is null && !allowed.Contains(job)) Count("newFalseAdmissions");
            var low=rules.AcceptBlock(log,q,abbr,q.Level-1,q.StartClassJobId);
            Check(low=="level" && rules.AcceptBlockForNativeJob(log,q,job,abbr,q.Level-1,q.StartClassJobId,true)==low,"low level");
            Count("lowLevel");
            if(q.Previous.Count>0)
            {
                var empty = new ClientQuestLog();
                var blocked = rules.AcceptBlock(empty,q,abbr,q.Level,q.StartClassJobId);
                Check(blocked=="prerequisite" && rules.AcceptBlockForNativeJob(empty,q,job,abbr,q.Level,q.StartClassJobId,true)==blocked,"prerequisite");
                Count("missingPrerequisite");
            }
        }
    }
    QuestCatalog? complete = null;
    string? fileError = null;
    try { complete = QuestCatalog.Load(path); }
    catch (Exception ex) when (ex is InvalidDataException or KeyNotFoundException or InvalidOperationException or FormatException)
    { fileError = $"{ex.GetType().Name}: {ex.Message}"; }
    if (complete is not null)
        foreach (var id in ids) Test(complete,id);
    else
    {
        // Use the unmodified quest JSON element; identify each unsupported row after the whole file failed.
        using var original = JsonDocument.Parse(File.ReadAllBytes(path));
        var rows = original.RootElement.GetProperty("quests").EnumerateArray().ToDictionary(r=>r.GetProperty("questId").GetInt32());
        var isolated = Path.Combine(Path.GetDirectoryName(args[0])!,"isolated.json");
        foreach (var id in ids)
        {
            File.WriteAllText(isolated,JsonSerializer.Serialize(new {quests=new[]{rows[id]}}));
            QuestCatalog single;
            try { single = QuestCatalog.Load(isolated); }
            catch (Exception ex) when (ex is InvalidDataException or KeyNotFoundException or InvalidOperationException or FormatException)
            {
                var frame = new System.Diagnostics.StackTrace(ex,true).GetFrames()?
                    .FirstOrDefault(x => Path.GetFileName(x.GetFileName())=="ClientQuests.cs");
                failures.Add(new {source=name,id,error=ex.GetType().Name,reason=ex.Message,
                    loaderLine=frame?.GetFileLineNumber()});
                continue;
            }
            Test(single,id);
        }
    }
    sourceResults.Add(new {name,requested=ids.Count,fullFileLoaded=complete is not null,fileError});
}
Console.WriteLine(JsonSerializer.Serialize(new {stats,failures,sources=sourceResults,tested=tested.Count}));
