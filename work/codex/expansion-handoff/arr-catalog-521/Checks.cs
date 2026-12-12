using Reimagined.Runs;
using System.Text.Json;

var catalog = QuestCatalog.Load(args[0]);
using var extra = JsonDocument.Parse(File.ReadAllBytes(args[1]));
var rules = new QuestRules(catalog);
void Require(bool pass) { if (!pass) throw new InvalidDataException("521 quest regression"); }
Require(catalog.Quests.Count == 521);
int blocked = 0;
foreach (var row in extra.RootElement.GetProperty("quests").EnumerateArray())
{
    var id = row.GetProperty("questId").GetInt32();
    var q = catalog.Find(id)!;
    var raw = row.GetProperty("steps").EnumerateArray().Single(s => s.GetProperty("type").GetString()=="unresolved");
    var seq = raw.GetProperty("seq").GetInt32();
    var evidence = raw.GetProperty("unresolvedEvidence");
    var step = q.Step(seq)!;
    var log = new ClientQuestLog();
    var progress = new QuestProgress { Slot=0, Seq=seq };
    log.Active[id] = progress;
    Require(q.Steps.Count == row.GetProperty("steps").GetArrayLength() && q.Previous.SequenceEqual(row.GetProperty("requirements").GetProperty("previous").EnumerateArray().Select(i=>i.GetInt32())));
    Require(step.Type=="unresolved" && !rules.Interact(log,q,evidence.GetProperty("object").GetInt32(),evidence.GetProperty("level").GetInt32()).Ok);
    Require(!rules.Emote(log,q,0,22).Ok && !rules.Talk(log,q,q.ReceiverNpc).Ok && !rules.HandOver(log,q,q.ReceiverNpc).Ok);
    Require(!rules.BattleResult(log,q,1,true).Ok && rules.CompleteBlock(log,q,q.ReceiverNpc)=="not-ready");
    Require(progress.Seq==seq && progress.Counters.Count==0);
    blocked++;
}
Require(blocked==3);
Console.WriteLine("PASS 521 loaded; three special objectives reject interaction, emote, talk, handover, battle result and reporting.");
