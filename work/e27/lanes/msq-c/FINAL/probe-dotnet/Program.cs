using System.Text.Json.Nodes;
using Reimagined.Runs;
// args: <HEAD playable.json> <work dir> <quest json>...  : engineering probe only, not client behaviour
var doc = JsonNode.Parse(File.ReadAllText(args[0]))!.AsObject();
var arr = doc["quests"]!.AsArray();
var ids = new List<int>();
foreach (var f in args.Skip(2)) { var q = JsonNode.Parse(File.ReadAllText(f))!; ids.Add((int)q["questId"]!); arr.Add(q); }
Directory.CreateDirectory(args[1]);
var path = Path.Combine(args[1], "playable.json");
File.WriteAllText(path, doc.ToJsonString());
var cat = QuestCatalog.Load(path);
var rules = new QuestRules(cat);
foreach (var id in ids)
{
    var def = cat.Find(id) ?? throw new Exception("not loaded " + id);
    Console.WriteLine($"loaded {def.Id} {def.Name} lv{def.Level} steps={string.Join(",", def.Steps.Select(s => s.Seq + ":" + s.Type + "x" + s.TargetNpcs.Count + "q" + s.Qty))} caps=[{string.Join(",", def.Capabilities)}] reachable={cat.Reachable(id)}");
    var log = new ClientQuestLog();
    Console.WriteLine("  accept before previous: " + (rules.AcceptBlock(log, def, "GLA", def.Level, 1) ?? "ok"));
    foreach (var pq in def.Previous) log.Completed.Add(pq);
    Console.WriteLine($"  accept lv{def.Level - 1}: " + (rules.AcceptBlock(log, def, "GLA", def.Level - 1, 1) ?? "ok"));
    Console.WriteLine($"  accept lv{def.Level}: " + (rules.AcceptBlock(log, def, "GLA", def.Level, 1) ?? "ok"));
    var (p, e) = rules.Accept(log, def, 1);
    Console.WriteLine($"  accepted seq={e.Seq}");
    foreach (var st in def.Steps.Where(s => s.Type == "talk"))
        foreach (var npc in st.TargetNpcs)
        {
            var r = rules.Talk(log, def, npc);
            Console.WriteLine($"  seq{st.Seq} talk {npc}: ok={r.Ok} reason={r.Reason} -> seq={(log.Active.TryGetValue(id, out var a) ? a.Seq : -1)}");
        }
    Console.WriteLine("  complete at receiver: " + (rules.CompleteBlock(log, def, def.ReceiverNpc) ?? "ok"));
}
