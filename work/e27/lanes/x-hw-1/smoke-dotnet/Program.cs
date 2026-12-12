using System.Text.Json.Nodes;
using Reimagined.Runs;
// E27 lane x-hw-1 rules probe. args: <HEAD playable.json> <lane data folder> <work dir>. Engineering output only, not client behaviour.
var doc = JsonNode.Parse(File.ReadAllText(args[0]))!.AsObject();
doc["quests"]!.AsArray().Add(JsonNode.Parse(File.ReadAllText(Path.Combine(args[1], "67136.json"))));
Directory.CreateDirectory(args[2]);
var path = Path.Combine(args[2], "playable.json");
File.WriteAllText(path, doc.ToJsonString());
var cat = QuestCatalog.Load(path);
var rules = new QuestRules(cat);
var def = cat.Find(67136) ?? throw new Exception("not loaded 67136");
Console.WriteLine($"== {def.Id} {def.Name} lv={def.Level} steps={string.Join(",", def.Steps.Select(s => s.Seq + ":" + s.Type))} caps=[{string.Join(",", def.Capabilities)}] reachable={cat.Reachable(67136)}");
var log = new ClientQuestLog();
Console.WriteLine("  accept before 67135: " + (rules.AcceptBlock(log, def, "GLA", 51, 1) ?? "ok"));
log.Completed.Add(67135);
Console.WriteLine("  accept lv50: " + (rules.AcceptBlock(log, def, "GLA", 50, 1) ?? "ok"));
Console.WriteLine("  accept lv51: " + (rules.AcceptBlock(log, def, "GLA", 51, 1) ?? "ok"));
var (p, e) = rules.Accept(log, def, 1);
Console.WriteLine($"  accepted seq={e.Seq}");
foreach (var (npc, label) in new[] { (1013028, "寶山 too early"), (1013022, "阿爾菲諾 non-target"), (1013020, "胴割") })
{
    var r = rules.Talk(log, def, npc);
    Console.WriteLine($"  talk {npc} {label}: ok={r.Ok} reason={r.Reason} seq={log.Active[67136].Seq}");
}
Console.WriteLine("  complete at 1013029 (non-receiver): " + (rules.CompleteBlock(log, def, 1013029) ?? "ok"));
Console.WriteLine("  complete at 1013028 寶山: " + (rules.CompleteBlock(log, def, 1013028) ?? "ok"));
