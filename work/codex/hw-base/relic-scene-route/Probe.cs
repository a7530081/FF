using System.Text.Json;
using Reimagined.Runs;

var settings = new JsonSerializerOptions(JsonSerializerDefaults.Web);
void Emit(object obj) => Console.WriteLine(JsonSerializer.Serialize(obj, settings));
void Check(bool condition, string reason)
{
    if (!condition) throw new InvalidDataException(reason);
}
string playable = Path.GetFullPath("data/original-client/quests/playable.json");
var off = QuestCatalog.Load(playable);
Check(off.Find(67747) == null, "baseline should not include candidate");
var catalog = QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/candidate.json"));
Check(catalog.Find(67747) != null && catalog.Quests.Count == off.Quests.Count+1, "trial merge failed");
using var svc = new RunService(JobData.LoadManifest("data/jobs"), Path.GetFullPath("synth.json"));
svc.AttachQuests(catalog);
svc.AttachItems(ItemCatalog.Load("data/original-client/items/items.json"), StarterData.Load(Environment.CurrentDirectory));
int index = 0;
Operation New(string actor = "hero") => new($"test-{++index}", $"owner-{actor}", actor);
foreach (var actor in new [] { "hero", "other", "level", "history" })
{
    svc.CreateCharacter(New(actor), "GLA");
    svc.FixtureVeteran(New(actor), actor != "history", actor == "level" ? 59 : 60);
}
Check(svc.QuestAccept(New("history"),67747,1013713).Reason=="prerequisite", "missing previous");
Check(svc.QuestAccept(New("level"),67747,1013713).Reason=="level", "low level");
var start = svc.GetQuestSnapshot(New());
Check(!RelicGate.Allow(start,"accept",1013713,478,5900430), "default on");
Check(!RelicGate.Allow(start with { JobId = 1 },"accept",1013713,478,5900430,true), "incorrect job");
Check(!RelicGate.Allow(start,"accept",1013713,402,5900430,true), "incorrect territory");
Check(!RelicGate.Allow(start,"complete",1016135,402,6084431,true), "premature report");
var initialGil = svc.GetInventorySnapshot(New()).Gil;
Emit(svc.GetQuestSnapshot(New()));
while (Console.ReadLine() is string line)
{
    using var request = JsonDocument.Parse(line);
    var cmd = request.RootElement;
    int id = cmd.GetProperty("questId").GetInt32();
    int npc = cmd.GetProperty("npc").GetInt32();
    Check(id==67747 && cmd.GetProperty("type").GetString()=="quest-op", "foreign request");
    string action = cmd.GetProperty("op").GetString()!;
    var operation = New();
    var snapshot = svc.GetQuestSnapshot(New());
    Check(action=="accept" ? RelicGate.Allow(snapshot,action,npc,478,5900430,true)
        : RelicGate.Allow(snapshot,action,npc,402,6084431,true), "rule gate");
    QuestOutcome answer;
    if (action == "accept")
    {
        Check(npc==1013713, "wrong issuer");
        answer = svc.QuestAccept(operation,id,npc);
        Check(answer.Accepted && answer.Entry?.Seq==255, "service failed acceptance");
        Check(svc.QuestAccept(operation,id,npc).Entry?.Seq==255, "accept replay");
    }
    else
    {
        int choice = cmd.GetProperty("choice").GetInt32();
        Check(action=="complete" && npc==1016135 && choice==0, "invalid receiver or choice");
        Check(svc.QuestComplete(New("other"),id,npc,choice).Reason=="not-active", "other character");
        Check(svc.QuestComplete(New(),id,1013713,choice).Reason=="wrong-npc", "wrong report NPC");
        answer = svc.QuestComplete(operation,id,npc,choice);
        Check(answer.Accepted && answer.Reward?.Gil==1071, "missing reward");
        Check(svc.QuestComplete(operation,id,npc,choice).Reward?.Gil==1071, "replay failure");
        Check(!svc.QuestComplete(New(),id,npc,choice).Accepted, "fresh receipt paid twice");
    }
    var state = svc.GetQuestSnapshot(New());
    long change = svc.GetInventorySnapshot(New()).Gil - initialGil;
    Check(change==(action=="accept" ? 0 : 1071), "incorrect net gil");
    Emit(new { answer, state, change });
}
