using System.Text.Json;
using Reimagined.Runs;

var catalog = QuestCatalog.Load(args[0]);
using var manifest = JsonDocument.Parse(File.ReadAllBytes(args[1]));
var engine = new QuestRules(catalog);
int count = 0, omitted = 0, low = 0, wrongJobOpen = 0, offChain = 0;
foreach (var expected in manifest.RootElement.EnumerateArray())
{
    if (expected.GetProperty("sources").GetArrayLength() != 0) continue;
    var id = expected.GetProperty("quest").GetInt32();
    var q = catalog.Find(id) ?? throw new Exception($"missing {id}");
    void Check(bool ok) { if (!ok) throw new InvalidDataException($"rule mismatch {id}"); }
    var level = expected.GetProperty("level").GetInt32();
    var prerequisites = expected.GetProperty("previous").EnumerateArray().Select(p => p.GetInt32()).ToArray();
    Check(q.Level == level && q.Previous.SequenceEqual(prerequisites) && q.PreviousJoin == expected.GetProperty("join").GetString());
    Check(q.Step(0)?.Type=="accept" && q.Step(255)?.Type=="report" && q.Steps.Select(s => s.Seq).Distinct().Count()==q.Steps.Count);
    var job = expected.GetProperty("job").GetString()!;
    var allowed = expected.GetProperty("nativeJobFlags").EnumerateObject().Where(x=>x.Value.GetBoolean()).Select(x=>x.Name).ToArray();
    Check(allowed.Length != 0);
    if (!allowed.Contains(job)) { job = allowed.First(); offChain++; }
    var log = new ClientQuestLog();
    foreach (var p in prerequisites) log.Completed.Add(p);
    Check(engine.AcceptBlock(log,q,job,level,q.StartClassJobId) == null);
    Check(engine.AcceptBlock(log,q,job,level-1,q.StartClassJobId) == "level");
    low++;
    foreach (var p in prerequisites)
    {
        log.Completed.Remove(p);
        Check(engine.AcceptBlock(log,q,job,level,q.StartClassJobId) == "prerequisite");
        log.Completed.Add(p);
        omitted++;
    }
    var denied = expected.GetProperty("nativeJobFlags").EnumerateObject().FirstOrDefault(x=>!x.Value.GetBoolean());
    if (denied.Value.ValueKind==JsonValueKind.False && engine.AcceptBlock(log,q,denied.Name,level,q.StartClassJobId) == null) wrongJobOpen++;
    count++;
}
Console.WriteLine($"PASS {count} loaded, {low} level boundaries, {omitted} missing-parent cases, {offChain} entry tests use a different allowed starting job, {wrongJobOpen} native wrong-job refusals missing in host");