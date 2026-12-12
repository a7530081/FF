using System.Text.Json;
using Reimagined.Runs;

var published = QuestCatalog.Load(args[0]);
var baseline = QuestCatalog.Load(args[1]);
var guarded = QuestCatalog.Load(args[2]);
void Check(bool ok, string message) { if (!ok) throw new InvalidDataException(message); }
Check(published.Quests.Count == 187 && baseline.Quests.Count == 1258 && guarded.Quests.Count == 1258, "catalog counts");
foreach (var (id, old) in published.Quests)
{
    var expected = JsonSerializer.Serialize(old);
    Check(JsonSerializer.Serialize(baseline.Find(id)) == expected && JsonSerializer.Serialize(guarded.Find(id)) == expected,
          $"shipped quest changed: {id}");
}
Check(guarded.Aliases.Count == published.Aliases.Count && published.Aliases.All(kv =>
    guarded.Aliases.TryGetValue(kv.Key, out var records) && records.SetEquals(kv.Value)), "aliases");
var baseRules = new QuestRules(baseline);
var guardedRules = new QuestRules(guarded);
int advanced = 0, protectedSources = 0;
using var data = JsonDocument.Parse(File.ReadAllBytes(args[3]));
foreach (var row in data.RootElement.EnumerateArray())
{
    int id = row.GetProperty("quest").GetInt32(), seq = row.GetProperty("sequence").GetInt32();
    int actor = row.GetProperty("actor").GetInt32(), level = row.GetProperty("nearestNative")[0][1].GetInt32();
    var original = baseline.Find(id)!;
    bool obj = original.Step(seq)!.Type == "interact-eobj";
    foreach (bool enabled in new[]{false,true})
    {
        var rules = enabled ? guardedRules : baseRules;
        var q = (enabled ? guarded : baseline).Find(id)!;
        var log = new ClientQuestLog();
        log.Active[id] = new QuestProgress{Seq = seq};
        var result = obj ? rules.Interact(log, q, actor, level) : rules.Talk(log, q, actor);
        bool moved = log.Active[id].Seq != seq;
        if (enabled)
        {
            Check(!result.Ok && !moved && log.Completed.Count == 0 && rules.CompleteBlock(log,q,q.ReceiverNpc) == "not-ready", $"source advanced: {id}");
            protectedSources++;
        }
        else if (moved) advanced++;
    }
}
Check(advanced == 30 && protectedSources == 33, "solo source behaviour");
Console.WriteLine(JsonSerializer.Serialize(new{published=published.Quests.Count, total=guarded.Quests.Count,
    protectedAliasKeys=guarded.Aliases.Count, earlyBefore=advanced, protectedSources}));
