using System.Text.Json;
using Reimagined.Runs;

var options = new JsonSerializerOptions { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };
var results = new List<object>();
var source = args[0];
var rows = JsonSerializer.Deserialize<Dictionary<int, QuestRow>>(File.ReadAllBytes(args[1]), options)!;
foreach (var file in Directory.GetFiles(source, "*.json").Order())
{
    using var doc = JsonDocument.Parse(File.ReadAllBytes(file));
    var definitions = doc.RootElement.GetProperty("quests").EnumerateArray().ToArray();
    string? wholeError = null;
    QuestCatalog? catalog = null;
    try { catalog = QuestCatalog.Load(file); }
    catch (Exception ex) when (ex is InvalidOperationException or KeyNotFoundException or FormatException or InvalidDataException)
    { wholeError = ex.GetType().Name + " " + ex.Message; }
    var checkedRows = new List<object>();
    foreach (var definition in definitions)
    {
        var id = definition.GetProperty("questId").GetInt32();
        if (!rows.TryGetValue(id, out var native)) continue;
        var one = catalog;
        try
        {
            if (one is null)
            {
                File.WriteAllText(args[2], JsonSerializer.Serialize(new { quests = new[] { definition } }));
                one = QuestCatalog.Load(args[2]);
            }
            var reward = one.Find(id)!.Rewards;
            var fixedPairs = reward.Items.Select(x => new Pair(x.ItemId, x.Count)).ToArray();
            var choices = reward.OptionalItems.Select(x => new Pair(x.ItemId, x.Count)).ToArray();
            var equal = fixedPairs.SequenceEqual(native.Fixed) && choices.SequenceEqual(native.Optional);
            checkedRows.Add(new { id, equal, fixedPairs, choices });
        }
        catch (Exception ex) when (ex is InvalidOperationException or KeyNotFoundException or FormatException or InvalidDataException)
        { checkedRows.Add(new { id, error = ex.GetType().Name + " " + ex.Message }); }
    }
    results.Add(new { file = Path.GetFileName(file), wholeError, checkedRows });
}
File.WriteAllText(args[3], JsonSerializer.Serialize(results, options));
record Pair(int ItemId, int Count);
record QuestRow(Pair[] Fixed, Pair[] Optional);
