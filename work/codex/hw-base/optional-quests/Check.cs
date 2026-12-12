using System.Text.Json;
using Reimagined.Runs;

var solo = QuestCatalog.Load(args[0]);
var all = QuestCatalog.Load(args[1]);
using var source = JsonDocument.Parse(File.ReadAllBytes(args[0]));
using var combined = JsonDocument.Parse(File.ReadAllBytes(args[1]));
var ids = combined.RootElement.GetProperty("quests").EnumerateArray().Select(row => row.GetProperty("questId").GetInt32()).ToArray();
if (ids.Distinct().Count() != ids.Length || ids.Any(id => all.Find(id) is null))
    throw new InvalidDataException("unexpected duplicate or missing quest");
var tested = 0;
var blockedTalk = 0;
foreach (var row in source.RootElement.GetProperty("quests").EnumerateArray()) {
    var id = row.GetProperty("questId").GetInt32();
    var requirements = row.GetProperty("requirements");
    var nativeSteps = row.GetProperty("steps").EnumerateArray().ToArray();
    var previous = requirements.GetProperty("previous").EnumerateArray().Select(n => n.GetInt32()).ToArray();
    foreach (var catalog in new[] { solo, all }) {
        var model = catalog.Find(id) ?? throw new InvalidDataException($"missing {id}");
        if (catalog.Reachable(id) || model.Name != row.GetProperty("name").GetString() || !model.Previous.SequenceEqual(previous) ||
            model.PreviousJoin != requirements.GetProperty("previousJoin").GetString() || model.Level != row.GetProperty("level").GetInt32() ||
            model.Steps.Count != nativeSteps.Length)
            throw new InvalidDataException($"wrong identity, prerequisites, stages or admission: {id}");
        var rw = row.GetProperty("rewards");
        if (rw.GetProperty("gil").GetInt64()!=model.Rewards.Gil || rw.GetProperty("expFactor").GetInt32()!=model.Rewards.ExpFactor)
            throw new InvalidDataException($"wrong scalar rewards: {id}");
        foreach (var (key,items) in new[]{("items",model.Rewards.Items),("optionalItems",model.Rewards.OptionalItems)}) {
            var expected=rw.GetProperty(key).EnumerateArray().Select(i=>new QuestRewardItemDef(i.GetProperty("itemId").GetInt32(),i.GetProperty("count").GetInt32()));
            if (!expected.SequenceEqual(items)) throw new InvalidDataException($"wrong item slots: {id} {key}");
        }
        var rules = new QuestRules(catalog);
        foreach (var step in nativeSteps) {
            var sequence = step.GetProperty("seq").GetInt32();
            var typ = step.GetProperty("type").GetString();
            if (model.Step(sequence)?.Type!=typ) throw new InvalidDataException($"wrong stage {id}/{sequence}");
            if (sequence is 0 or 255) continue;
            if (typ!="unresolved") throw new InvalidDataException($"unproven stage type {id}/{sequence}");
            var log = new ClientQuestLog();
            var progress = new QuestProgress { Seq=sequence };
            log.Active.Add(id,progress);
            var npc = step.GetProperty("listeners").EnumerateArray().Select(l => l[0].GetInt32()).FirstOrDefault();
            if (rules.Talk(log,model,npc).Ok || progress.Seq!=sequence || log.Completed.Count!=0)
                throw new InvalidDataException($"talk credited on {id}/{sequence}");
            blockedTalk++;
        }
    }
    tested++;
}
Console.WriteLine(JsonSerializer.Serialize(new { tested, combined=ids.Length, blockedTalk }));
