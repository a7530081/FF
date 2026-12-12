using System.Text.Json;
using Reimagined.Runs;

var original = QuestCatalog.Load(args[0]);
var guarded = QuestCatalog.Load(args[1]);
var old = original.Find(67279)!;
var q = guarded.Find(67279)!;
var rules = new QuestRules(guarded);
var originalRules = new QuestRules(original);
int cases = 0;
foreach (var active in new[] { false, true })
foreach (var seq in new[] { 0, 1, 255 })
foreach (var npc in new[] { 1012217, 1011952, 1 }) {
    var log = new ClientQuestLog();
    if (active) log.Active.Add(q.Id, new QuestProgress { Seq = seq });
    var baselineAllows = originalRules.CompleteBlock(log, old, npc) is null;
    if (baselineAllows != (active && seq == 255 && npc == 1011952))
        throw new InvalidDataException("original report check changed");
    if (rules.CompleteBlock(log,q,npc) is null || rules.HandOver(log,q,npc).Ok ||
        rules.Talk(log,q,npc).Ok || guarded.Reachable(q.Id) || log.Completed.Count != 0 ||
        (active && log.Active[q.Id].Seq != seq))
        throw new InvalidDataException("ungrounded progress");
    cases++;
}
Console.WriteLine(JsonSerializer.Serialize(new { cases, reportAuthorized=0, inventoryMutations=0 }));

