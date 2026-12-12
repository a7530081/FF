using System.Text.Json.Nodes;
using Reimagined.Runs;
Console.OutputEncoding = System.Text.Encoding.UTF8;
// args: <HEAD playable.json> <lane folder> <work dir> <ids...>
var doc = JsonNode.Parse(File.ReadAllText(args[0]))!.AsObject();
var arr = doc["quests"]!.AsArray();
var ids = args.Skip(3).Select(int.Parse).ToArray();
foreach (var id in ids) arr.Add(JsonNode.Parse(File.ReadAllText(Path.Combine(args[1], id + ".json"))));
Directory.CreateDirectory(args[2]);
var path = Path.Combine(args[2], "playable.json");
File.WriteAllText(path, doc.ToJsonString());
var cat = QuestCatalog.Load(path);
var rules = new QuestRules(cat);
foreach (var id in ids)
{
    var def = cat.Find(id) ?? throw new Exception("not loaded " + id);
    Console.WriteLine($"== {def.Id} {def.Name} L{def.Level} steps={string.Join(",", def.Steps.Select(s => s.Seq + ":" + s.Type + (s.Qty > 1 ? "x" + s.Qty : "")))} caps=[{string.Join(",", def.Capabilities)}] prev=[{string.Join(",", def.Previous)}] reachable={cat.Reachable(id)}");
    var log = new ClientQuestLog();
    Console.WriteLine("  accept without prev: " + (rules.AcceptBlock(log, def, "GLA", 60, 1) ?? "ok"));
    foreach (var p in def.Previous) log.Completed.Add(p);
    Console.WriteLine("  accept lv59: " + (rules.AcceptBlock(log, def, "GLA", 59, 1) ?? "ok"));
    Console.WriteLine("  accept lv60: " + (rules.AcceptBlock(log, def, "GLA", 60, 1) ?? "ok"));
    var (_, e) = rules.Accept(log, def, 1);
    Console.WriteLine($"  accepted seq={e.Seq}");
    foreach (var st in def.Steps.Where(s => s.Seq != 0 && s.Type == "talk"))
    {
        var wrong = rules.Talk(log, def, def.ReceiverNpc);
        Console.WriteLine($"  seq {st.Seq}: receiver talk too early -> ok={wrong.Ok} reason={wrong.Reason}");
        foreach (var t in st.TargetNpcs)
        {
            var r = rules.Talk(log, def, t);
            Console.WriteLine($"  talk {t} ok={r.Ok} reason={r.Reason} seq={log.Active[id].Seq}");
        }
    }
    Console.WriteLine("  complete at receiver: " + (rules.CompleteBlock(log, def, def.ReceiverNpc) ?? "ok"));
}
