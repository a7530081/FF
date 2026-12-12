using System.Text.Json.Nodes;
using Reimagined.Runs;
// args: <playable.json> <65588.json> <work dir>
var doc = JsonNode.Parse(File.ReadAllText(args[0]))!;
var q = JsonNode.Parse(File.ReadAllText(args[1]))!;
doc["quests"]!.AsArray().Add(q);
Directory.CreateDirectory(args[2]);
var path = Path.Combine(args[2], "playable.json");
File.WriteAllText(path, doc.ToJsonString());
var cat = QuestCatalog.Load(path);
var def = cat.Find(65588) ?? throw new Exception("not loaded");
Console.WriteLine($"loaded {def.Id} {def.Name} lv{def.Level} steps={string.Join(",", def.Steps.Select(s => s.Seq + ":" + s.Type))} caps=[{string.Join(",", def.Capabilities)}]");
var rules = new QuestRules(cat);
var log = new ClientQuestLog();
Console.WriteLine("accept before 66996: " + (rules.AcceptBlock(log, def, "GLA", 50, 1) ?? "ok"));
log.Completed.Add(66996);
Console.WriteLine("accept lv49: " + (rules.AcceptBlock(log, def, "GLA", 49, 1) ?? "ok"));
Console.WriteLine("accept lv50: " + (rules.AcceptBlock(log, def, "GLA", 50, 1) ?? "ok"));
var (p, e) = rules.Accept(log, def, 1);
Console.WriteLine($"accepted seq={e.Seq}");
foreach (var (npc, label) in new[] { (1009959, "伊爾伯德 at seq1 (not target)"), (1010078, "阿爾菲諾"), (1010078, "阿爾菲諾 at seq2 (not target)"), (1009959, "伊爾伯德") })
{
    var r = rules.Talk(log, def, npc);
    Console.WriteLine($"talk {npc} {label}: ok={r.Ok} reason={r.Reason} seq={log.Active[65588].Seq}");
}
Console.WriteLine("complete at 伊爾伯德: " + (rules.CompleteBlock(log, def, 1009959) ?? "ok"));
Console.WriteLine("complete at 勞班: " + (rules.CompleteBlock(log, def, 1008700) ?? "ok"));
Console.WriteLine("reachable: " + cat.Reachable(65588));
