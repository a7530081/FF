using Reimagined.Runs;
using System.Text.Json;

var file = args[0];
var catalog = QuestCatalog.Load(file);
using var data = JsonDocument.Parse(File.ReadAllBytes(file));
var rows = data.RootElement.GetProperty("quests");
if (rows.GetArrayLength() != int.Parse(args[1])) throw new InvalidDataException();
int stages = 0;
foreach (var row in rows.EnumerateArray()) {
    int id = row.GetProperty("questId").GetInt32();
    var q = catalog.Find(id) ?? throw new InvalidDataException($"missing {id}");
    if (row.GetProperty("enabled").GetBoolean() || row.GetProperty("clientEvidenceComplete").GetBoolean()
        || q.Steps.Count != row.GetProperty("steps").GetArrayLength()
        || q.Step(0) is null || q.Step(255) is null
        || q.Steps.Select(s => s.Seq).Distinct().Count() != q.Steps.Count
        || !q.Previous.SequenceEqual(row.GetProperty("requirements").GetProperty("previous").EnumerateArray().Select(e => e.GetInt32())))
        throw new InvalidDataException($"definition disagrees {id}");
    stages += q.Steps.Count;
}
Console.WriteLine($"DEFINITIONS {rows.GetArrayLength()}/{args[1]}, {stages} steps");
