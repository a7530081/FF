using System.Text.Json.Nodes;
using Reimagined.Runs;
// args: <HEAD playable.json> <lane folder> <work dir>
var doc = JsonNode.Parse(File.ReadAllText(args[0]))!.AsObject();
var arr = doc["quests"]!.AsArray();
foreach (var f in new[] { "69415.json", "66993.json" }) arr.Add(JsonNode.Parse(File.ReadAllText(Path.Combine(args[1], f))));
Directory.CreateDirectory(args[2]);
var path = Path.Combine(args[2], "playable.json");
File.WriteAllText(path, doc.ToJsonString());
var cat = QuestCatalog.Load(path);
var rules = new QuestRules(cat);
void Run(int id, int prev, (int npc, string label)[] talks, int receiver)
{
    var def = cat.Find(id) ?? throw new Exception("not loaded " + id);
    Console.WriteLine($"== {def.Id} {def.Name} steps={string.Join(",", def.Steps.Select(s => s.Seq + ":" + s.Type + (s.Qty > 1 ? "x" + s.Qty : "")))} caps=[{string.Join(",", def.Capabilities)}] reachable={cat.Reachable(id)}");
    var log = new ClientQuestLog();
    Console.WriteLine("  accept before prev: " + (rules.AcceptBlock(log, def, "GLA", 50, 1) ?? "ok"));
    log.Completed.Add(prev);
    Console.WriteLine("  accept lv49: " + (rules.AcceptBlock(log, def, "GLA", 49, 1) ?? "ok"));
    Console.WriteLine("  accept lv50: " + (rules.AcceptBlock(log, def, "GLA", 50, 1) ?? "ok"));
    var (p, e) = rules.Accept(log, def, 1);
    Console.WriteLine($"  accepted seq={e.Seq}");
    foreach (var (npc, label) in talks)
    {
        var r = rules.Talk(log, def, npc);
        Console.WriteLine($"  talk {npc} {label}: ok={r.Ok} reason={r.Reason} seq={log.Active[id].Seq}");
    }
    Console.WriteLine($"  complete at {receiver}: " + (rules.CompleteBlock(log, def, receiver) ?? "ok"));
}
Run(69415, 69414, new[] { (1002058, "弗弗魯帕 too early"), (1008595, "雅・修朵拉"), (1008546, "敏菲利亞 non-target"), (1002058, "弗弗魯帕") }, 1008597);
Run(66993, 66992, new[] {
    (1009128, "阿爾菲諾 seq1"),
    (1003282, "雷納"), (1003282, "雷納 again"), (1009133, "里奧爾"), (1000915, "卡爾瓦蘭"), (1000918, "羅絲溫"), (1001000, "赫・納恩薩"),
    (1009129, "阿爾菲諾 seq3"), (1009130, "阿爾菲諾 seq4"),
    (1009140, "伊西多爾 non-target"), (1009138, "勞倫修斯"), (1009139, "阿麗亞娜"), (1000248, "賽因古蕾德"), (1006263, "于爾桑代爾"),
    (1009131, "阿爾菲諾 seq6"), (1009132, "阿爾菲諾 seq7"),
    (1009135, "威爾雷德"), (1009136, "奧爾森"), (1001679, "辛特戈特"), (1001657, "蘭德伯特"), (1001691, "耶蘿・姆恩"),
    (1009132, "阿爾菲諾 seq9") }, 1009021);
