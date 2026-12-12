// E28 quest-var-sync: records the switch-off quest bytes of the code BEFORE the capability (run once, before any src change).
// Writes tests/Reimagined.QuestVars.Checks/golden-off.json; saves go under work/e28/tmp/golden (deleted by nobody; scratch).
using System.Text.Json;
using Reimagined.OriginalFront;
using Reimagined.QuestVars.Checks;
using Reimagined.Runs;
var project = args[0];
var tmp = Path.Combine(project, "work", "e28", "tmp", "golden", Guid.NewGuid().ToString("N")); Directory.CreateDirectory(tmp);
var itemsJson = Path.Combine(project, "data/original-client/items/items.json");
var cat = ItemCatalog.Load(itemsJson); var starters = StarterData.Load(project);
var shops = ShopCatalog.Load(Path.Combine(project, "data/original-client/items/shops.json"), itemsJson);
var skills = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
var playable = Path.Combine(project, "data/original-client/quests/playable.json");
Environment.SetEnvironmentVariable("OF_QUEST_TRADE_MULTI", "1"); Environment.SetEnvironmentVariable("OF_QUEST_ALLOW_HANDOVER", "1");
var merged = QuestCatalog.Load(QuestTrial.Resolve(playable, project, tmp, [66207, 66003], _ => { }));
var outDoc = new SortedDictionary<string, string>();
foreach (var id in Flows.GoldenQuests)
{
    var q = merged.Find(id)!;
    var s = Flows.Fresh(skills, cat, starters, shops, Path.Combine(tmp, id + ".json"), merged, Math.Max(1, q.Level), q.Previous);
    outDoc[id.ToString()] = Flows.Text(Flows.Run(s, q));
}
File.WriteAllText(Path.Combine(project, "tests/Reimagined.QuestVars.Checks/golden-off.json"), JsonSerializer.Serialize(new { schema = "quest-vars-golden-off/1",
    note = "switch-off bytes recorded from the code before quest-var-sync (OF_QUEST_TRADE_MULTI=1, OF_QUEST_ALLOW_HANDOVER=1, OF_QUEST_VARS unset)", flows = outDoc },
    new JsonSerializerOptions { WriteIndented = true, Encoder = System.Text.Encodings.Web.JavaScriptEncoder.UnsafeRelaxedJsonEscaping }));
Console.WriteLine("written " + outDoc.Count);
foreach (var (k, v) in outDoc) Console.WriteLine("== " + k + "\n" + v);
