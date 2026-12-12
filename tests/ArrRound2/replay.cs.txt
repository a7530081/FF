using System.Text.Json;
using Reimagined.Runs;

var root = Path.GetFullPath(args[0]);
var contracts = Directory.GetFiles(Path.Combine(root,"data/original-client/duties/result-contracts"),"*.json")
    .Select(p => JsonDocument.Parse(File.ReadAllBytes(p)).RootElement).ToList();
var fixture = QuestCatalog.Load(Path.Combine(root, "fixture.json"));
var catalog = DutyCatalog.Load(Path.Combine(root,"data/original-client/duties"));
var rules = new QuestRules(fixture);
foreach (var r in contracts) {
    var cfc = r.GetProperty("cfc").GetInt32();
    var qid = r.GetProperty("quest").GetInt32();
    if (catalog.Duties.ContainsKey(cfc)) throw new Exception("unsafe admission");
    var quest = fixture.Find(qid) ?? throw new Exception("quest missing");
    var wanted = r.GetProperty("clearSequence").EnumerateArray().Select(v=>v.GetInt32()).ToHashSet();
    foreach (var step in quest.Steps) {
        var log = new ClientQuestLog();
        var progress = new QuestProgress { Seq = step.Seq };
        log.Active.Add(qid,progress);
        if (rules.DutyCleared(log,99999).Count!=0) throw new Exception("foreign clear");
        var credited = rules.DutyCleared(log,cfc).Count==1;
        var expected = wanted.Contains(step.Seq);
        if (credited!=expected || progress.Seq!=(expected ? quest.NextSeq(step.Seq) : step.Seq)) throw new Exception($"{cfc}/{qid}/{step.Seq} expected {expected}");
        if (rules.DutyCleared(log,cfc).Count!=0) throw new Exception("duplicate clear");
    }
    Console.WriteLine($"{cfc} Q{qid} {quest.Steps.Count} steps PASS");
}
