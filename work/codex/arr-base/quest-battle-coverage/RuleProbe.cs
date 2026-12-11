using System.Text.Json;
using Reimagined.Runs;

if (args.Length != 2) throw new ArgumentException("Expected checkout and output path.");
var root = Path.GetFullPath(args[0]);
if (!File.Exists(Path.Combine(root, "b2-base.json"))) throw new InvalidOperationException("Use the private B2 checkout.");
var battles = Path.Combine(root, "data/original-client/quest-battles");
var catalog = QuestCatalog.Load(Path.Combine(root, "b2-final/playable.json"));
var rules = new QuestRules(catalog);
var names = QuestBattleDef.GatingNames(battles);
using var index = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(battles, "index.json")));
var rows = new List<object>();
foreach (var row in index.RootElement.GetProperty("battles").EnumerateArray())
{
    var questId = row.GetProperty("questId").GetInt32();
    var battleId = row.GetProperty("questBattleId").GetInt32();
    var definition = QuestBattleDef.Load(Path.Combine(battles, $"{battleId}.json"), names.GetValueOrDefault(battleId));
    var session = new QuestBattleRun(definition, 0);
    var start = session.Start();
    bool? knockout = null, timeout = null;
    if (definition.Complete)
    {
        foreach (var wave in definition.Waves)
            foreach (var enemy in wave) session.Defeated(enemy.Param);
        if (session.Phase != "won") throw new InvalidOperationException($"{questId}/{battleId} did not finish.");
        knockout = new QuestBattleRun(definition, 0).PlayerDown().Phase == "lost";
        if (definition.TimeLimitSeconds > 0)
            timeout = new QuestBattleRun(definition, 0).Tick(definition.TimeLimitSeconds).Phase == "lost";
        if (knockout != true || timeout == false) throw new InvalidOperationException("Loss guard failed.");
    }
    else if (start.Phase != "unavailable" || start.Spawn.Count != 0)
        throw new InvalidOperationException("Incomplete configuration spawned enemies.");
    var stepChecks = new List<object>();
    var quest = catalog.Find(questId);
    if (quest != null)
    {
        foreach (var step in quest.Steps.Where(s => s.Type == "quest-battle"))
        {
            ClientQuestLog Log()
            {
                var log = new ClientQuestLog();
                log.Active[questId] = new QuestProgress { Seq = step.Seq };
                return log;
            }
            var accepted = Log();
            var win = rules.BattleResult(accepted, quest, battleId, true);
            var denied = Log();
            var loss = rules.BattleResult(denied, quest, battleId, false);
            var wrong = Log();
            var wrongId = rules.BattleResult(wrong, quest, 999999, true);
            if (wrongId.Ok || wrong.Active[questId].Seq != step.Seq || loss.Ok || denied.Active[questId].Seq != step.Seq)
                throw new InvalidOperationException("Wrong result or defeat advanced the log.");
            if (win.Ok && accepted.Active[questId].Seq != (quest.NextSeq(step.Seq) ?? 255))
                throw new InvalidOperationException("Win did not advance to the next step.");
            stepChecks.Add(new { seq = step.Seq, boundId = step.QuestBattleId, acceptsWin = win.Ok,
                winReason = win.Reason, afterWin = accepted.Active[questId].Seq, afterLoss = denied.Active[questId].Seq,
                wrongIdRejected = !wrongId.Ok });
        }
    }
    rows.Add(new { quest = questId, battle = battleId, fileOwner = definition.QuestId,
        complete = definition.Complete, unbound = definition.Unbound, startPhase = start.Phase,
        waves = definition.Waves.Select(w => w.Select(e => new { e.Param, e.BNpcBaseId, e.BNpcNameId, e.Name })),
        simulatedEndPhase = session.Phase, knockoutLost = knockout, timeoutLost = timeout,
        stepChecks });
}
if (rows.Count != 103) throw new InvalidOperationException("Scope changed.");
File.WriteAllText(args[1], JsonSerializer.Serialize(rows));
Console.WriteLine($"Verified {rows.Count} quest/battle pairs.");
