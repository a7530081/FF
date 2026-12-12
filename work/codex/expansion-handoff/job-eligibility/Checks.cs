using System.Text.Json;
using Reimagined.Runs;

var catalog = QuestCatalog.Load(args[0]);
var engine = new QuestRules(catalog);
using var data = JsonDocument.Parse(File.ReadAllBytes(args[1]));
var jobs = data.RootElement.GetProperty("jobs").EnumerateObject().ToDictionary(p => int.Parse(p.Name),p=>p.Value.GetProperty("Abbreviation").GetString()!);
int pairs = 0, passed = 0, refused = 0, lowerLevel = 0, oldOpen = 0, missing = 0;
foreach (var row in data.RootElement.GetProperty("quests").EnumerateArray())
{
    var id = row.GetProperty("quest").GetInt32();
    var q = catalog.Find(id) ?? throw new Exception($"missing quest {id}");
    var allowed = row.GetProperty("jobs").EnumerateArray().Select(x=>x.GetInt32()).ToHashSet();
    void Check(bool ok) { if (!ok) throw new InvalidDataException($"eligibility mismatch {id}"); }
    var log = new ClientQuestLog();
    foreach (var p in q.Previous) log.Completed.Add(p);
    foreach (var (job,abbr) in jobs)
    {
        var prior = engine.AcceptBlock(log,q,abbr,q.Level, q.StartClassJobId);
        Check(engine.AcceptBlockForNativeJob(log,q,job,abbr,q.Level,q.StartClassJobId)==prior);
        var answer = engine.AcceptBlockForNativeJob(log,q,job,abbr,q.Level,q.StartClassJobId,true);
        Check(answer==(allowed.Contains(job)?null:"class"));
        Check(engine.AcceptBlockForNativeJob(log,q,job,abbr,q.Level-1,q.StartClassJobId,true)=="level");
        lowerLevel++;
        Check(engine.AcceptBlockForNativeJob(log,q,job,abbr+"?",q.Level,q.StartClassJobId,true)=="class");
        if (answer==null) passed++; else { refused++; if (prior==null) oldOpen++; }
        pairs++;
    }
    int okjob=allowed.First(); string okabbr=jobs[okjob];
    foreach (var p in q.Previous)
    {
        log.Completed.Remove(p);
        Check(engine.AcceptBlockForNativeJob(log,q,okjob,okabbr,q.Level,q.StartClassJobId,true)=="prerequisite");
        log.Completed.Add(p);
        missing++;
    }
    Check(engine.AcceptBlockForNativeJob(log,q,999,okabbr,q.Level,q.StartClassJobId,true)=="class");
    Check(engine.AcceptBlockForNativeJob(log,q with { Id = -1 },okjob,okabbr,q.Level,q.StartClassJobId,true)=="unreviewed-quest");
}
if(pairs!=153*42 || passed+refused!=pairs || lowerLevel!=pairs) throw new Exception("test scope changed");
Console.WriteLine($"PASS {pairs} pairs; {passed} allowed; {refused} refused; {oldOpen} previous false admissions; {lowerLevel} low-level rejections; {missing} missing prerequisite rejections");
