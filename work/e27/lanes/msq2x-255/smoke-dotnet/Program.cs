using System.Text.Json.Nodes;
using Reimagined.Runs;
// args: <playable.json> <lane 65963.json> <work dir>
var doc = JsonNode.Parse(File.ReadAllText(args[0]))!.AsObject();
var q = JsonNode.Parse(File.ReadAllText(args[1]))!;
doc["quests"]!.AsArray().Add(q);
Directory.CreateDirectory(args[2]);
var path = Path.Combine(args[2], "playable.json");
File.WriteAllText(path, doc.ToJsonString());
var cat = QuestCatalog.Load(path);
var def = cat.Find(65963) ?? throw new Exception("not loaded");
Console.WriteLine($"catalog quests={doc["quests"]!.AsArray().Count}; loaded {def.Id} {def.Name} lv{def.Level} steps={string.Join(",", def.Steps.Select(s => s.Seq + ":" + s.Type))} caps=[{string.Join(",", def.Capabilities)}]");
var rules = new QuestRules(cat);
var log = new ClientQuestLog();
Console.WriteLine("accept before 65962: " + (rules.AcceptBlock(log, def, "GLA", 50, 1) ?? "ok"));
log.Completed.Add(65962);
Console.WriteLine("accept after 65962 lv50: " + (rules.AcceptBlock(log, def, "GLA", 50, 1) ?? "ok"));
var (p, e) = rules.Accept(log, def, 1);
Console.WriteLine($"accepted seq={e.Seq}");
foreach (var (npc, label) in new[] { (1010998, "皮平 too early"), (1001821, "巴薩羅繆 (non-completing)"), (1010997, "娜娜莫的侍女"), (1011622, "阿爾菲諾 (non-completing)"), (1010998, "皮平") })
{
    var r = rules.Talk(log, def, npc);
    Console.WriteLine($"talk {npc} {label}: ok={r.Ok} reason={r.Reason} seq={log.Active[65963].Seq}");
}
Console.WriteLine("complete at 雅艾勒: " + (rules.CompleteBlock(log, def, 1006401) ?? "ok"));
Console.WriteLine("complete at 奧爾什方: " + (rules.CompleteBlock(log, def, 1006384) ?? "ok"));
Console.WriteLine("reachable 65963: " + cat.Reachable(65963) + "; reachable 65964: " + cat.Reachable(65964));
