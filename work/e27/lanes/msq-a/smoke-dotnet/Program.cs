using System.Text.Json.Nodes;
using Reimagined.Runs;
// args: <e27-a 65949.json> <work dir>
var q = JsonNode.Parse(File.ReadAllText(args[0]))!;
var doc = new JsonObject { ["schema"] = "smoke", ["quests"] = new JsonArray(q) };
Directory.CreateDirectory(args[1]);
var path = Path.Combine(args[1], "playable.json");
File.WriteAllText(path, doc.ToJsonString());
var cat = QuestCatalog.Load(path);
var def = cat.Find(65949) ?? throw new Exception("not loaded");
Console.WriteLine($"loaded {def.Id} {def.Name} lv{def.Level} steps={string.Join(",", def.Steps.Select(s => s.Seq + ":" + s.Type))} caps=[{string.Join(",", def.Capabilities)}]");
var rules = new QuestRules(cat);
var log = new ClientQuestLog();
Console.WriteLine("accept before grant: " + (rules.AcceptBlock(log, def, "GLA", 10, 1) ?? "ok"));
log.Completed.Add(65951);
Console.WriteLine("accept lv9: " + (rules.AcceptBlock(log, def, "GLA", 9, 1) ?? "ok"));
Console.WriteLine("accept lv10: " + (rules.AcceptBlock(log, def, "GLA", 10, 1) ?? "ok"));
var (p, e) = rules.Accept(log, def, 1);
Console.WriteLine($"accepted seq={e.Seq}");
foreach (var (npc, label) in new[] { (1002240, "wrong npc at seq1 (卡・南戈)"), (1002237, "吉姆托塔"), (1002240, "卡・南戈"), (1002464, "海盜手下 (non-completing)"), (1002463, "可疑的海盜") })
{
    var r = rules.Talk(log, def, npc);
    Console.WriteLine($"talk {npc} {label}: ok={r.Ok} reason={r.Reason} seq={log.Active[65949].Seq}");
}
var eo = rules.Interact(log, def, 2000766, 0);
Console.WriteLine($"eobj 2000766 at seq {log.Active[65949].Seq}: ok={eo.Ok} reason={eo.Reason}");
Console.WriteLine("complete at 阿特比爾姆: " + (rules.CompleteBlock(log, def, 1002238) ?? "ok"));
Console.WriteLine("complete at 吉姆托塔: " + (rules.CompleteBlock(log, def, 1002237) ?? "ok"));
Console.WriteLine("reachable: " + cat.Reachable(65949));
