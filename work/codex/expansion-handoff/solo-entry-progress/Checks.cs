using System.Text.Json;
using Reimagined.Runs;

var before = QuestCatalog.Load(args[0]);
var after = QuestCatalog.Load(args[1]);
var original = new QuestRules(before);
var guarded = new QuestRules(after);
using var input = JsonDocument.Parse(File.ReadAllBytes(args[2]));
var observations = new List<object>();
foreach (var pair in input.RootElement.EnumerateObject())
{
    int id = int.Parse(pair.Name);
    var r = pair.Value;
    var seq = r.GetProperty("sequence").GetInt32();
    var actor = r.GetProperty("actor").GetInt32();
    var level = r.GetProperty("level").GetInt32();
    var type = r.GetProperty("originalType").GetString();
    bool potentialCredit = type is "talk" or "interact-eobj";
    int beforeSequence = -1;
    foreach (bool enabled in new[] { false, true })
    {
        var rules = enabled ? guarded : original;
        var q = (enabled ? after : before).Find(id)!;
        var log = new ClientQuestLog();
        var p = new QuestProgress { Seq = seq };
        log.Active.Add(id, p);
        var incorrect = type == "interact-eobj"
            ? rules.Interact(log, q, -1, level) : rules.Talk(log, q, -1);
        if (incorrect.Ok || p.Seq != seq) throw new Exception($"unexpected wrong-target credit: {id}");
        var use = type == "interact-eobj"
            ? rules.Interact(log, q, actor, level) : rules.Talk(log, q, actor);
        if (enabled)
        {
            if (use.Ok || p.Seq != seq || p.Counters.Count != 0 || p.Flags != 0 ||
                log.Completed.Count != 0 || rules.CompleteBlock(log, q, q.ReceiverNpc) != "not-ready")
                throw new Exception($"source touched progress: {id}");
        }
        else
        {
            beforeSequence = p.Seq;
            if (use.Ok != potentialCredit || (p.Seq != seq) != potentialCredit)
                throw new Exception($"source behaviour changed: {id} {type} -> {p.Seq} ({use.Ok})");
        }
    }
    observations.Add(new { quest = id, source = actor, type, seq, beforeSequence, guardedSequence = seq });
}
Console.WriteLine(JsonSerializer.Serialize(observations));
