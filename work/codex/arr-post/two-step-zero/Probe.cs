using System.Text.Json;
using Reimagined.Runs;

var options = new JsonSerializerOptions(JsonSerializerDefaults.Web);
void Check(bool value, string label)
{
    if (!value) throw new InvalidDataException(label);
}
void Emit(object value) => Console.WriteLine(JsonSerializer.Serialize(value, options));
var old = QuestCatalog.Load("data/original-client/quests/playable.json");
var book = QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/candidates.json"));
int[] expected = [66543,66458,66482,66526,66551,66561,66583,66688];
Check(book.Quests.Keys.Order().SequenceEqual(expected.Order()), "scope");
Check(expected.All(id => !book.Reachable(id) && old.Find(id)==null), "registration");
Check(book.QuestExp != null, "experience table");
using var service = new RunService(JobData.LoadManifest("data/jobs"), Path.GetFullPath("isolated.json"));
service.AttachQuests(book);
service.AttachItems(ItemCatalog.Load("data/original-client/items/items.json"), StarterData.Load(Environment.CurrentDirectory));
int serial = 0;
Operation Op(int id) => new($"synthetic-{++serial}", "fixture", $"role-{id}");
var initial = new Dictionary<int,long>();
var acceptance = new Dictionary<int,Operation>();
var closed = new HashSet<int>();
bool reached204 = false;
while (Console.ReadLine() is string line)
{
    using var doc = JsonDocument.Parse(line);
    var msg = doc.RootElement;
    var op = msg.GetProperty("op").GetString();
    var id = msg.GetProperty("questId").GetInt32();
    var q = book.Find(id)!;
    Check(q.Step(255) is { Qty:0, Type:"report" } report && report.TargetNpcs.SequenceEqual(new[]{q.ReceiverNpc}), "single receiver");
    if (op=="initial")
    {
        service.CreateCharacter(Op(id),"GLA");
        Check(service.QuestAccept(Op(id),id,q.IssuerNpc).Reason=="level", "insufficient level");
        service.PriorForReplay(Op(id),q.Previous.ToArray());
        Check(service.QuestAccept(Op(id),id,q.ReceiverNpc).Reason=="wrong-npc", "wrong issuer");
        Check(!service.QuestComplete(Op(id),id,q.ReceiverNpc,0).Accepted, "unaccepted");
        initial.Add(id,service.GetInventorySnapshot(Op(id)).Gil);
        Emit(service.GetQuestSnapshot(Op(id)));
        continue;
    }
    if (op=="arrival-fixture")
    {
        Check(id==66543 && !reached204 && msg.GetProperty("acceptance").GetString()==acceptance[id].Id,
              "correlation");
        var snapshot = service.GetQuestSnapshot(Op(id));
        Check(snapshot.Active.Single().Seq==255 && !snapshot.Completed.Contains(id), "no transit credit");
        Check(service.GetInventorySnapshot(Op(id)).Gil==initial[id], "no transit payout");
        reached204 = true;
        Emit(snapshot);
        continue;
    }
    Check(msg.GetProperty("type").GetString()=="quest-op","operation type");
    var npc = msg.GetProperty("npc").GetInt32();
    var token = Op(id);
    QuestOutcome answer;
    if (op=="accept")
    {
        Check(npc==q.IssuerNpc, "issuer");
        answer = service.QuestAccept(token,id,npc);
        acceptance.Add(id,token);
        Check(answer.Accepted && answer.Entry is { Seq:255, AcceptJob:19 } && !answer.Entry.Counters.Any(), "zero quantity");
        Check(service.QuestAccept(token,id,npc).Entry?.Seq==255, "accept replay");
        Check(service.QuestAccept(Op(id),id,npc).Reason=="already-active", "duplicate accept");
        Check(service.QuestTalk(Op(id),id,q.ReceiverNpc).Reason=="not-a-talk-step", "plain talk cannot complete");
        if (id==66543)
            Check(service.QuestComplete(Op(id),id,1000423,0).Reason=="wrong-npc", "route-only actor");
    }
    else
    {
        Check(op=="complete" && npc==q.ReceiverNpc && msg.GetProperty("choice").GetInt32()==0, "report");
        Check(id!=66543 || reached204, "missing simulated arrival");
        Check(service.QuestComplete(Op(id),id,q.IssuerNpc,0).Reason=="wrong-npc", "wrong receiver");
        answer = service.QuestComplete(token,id,npc,0);
        Check(answer.Accepted && answer.Reward?.Gil==q.Rewards.Gil && answer.Reward.Items.Count==0, "reward");
        var repeated = service.QuestComplete(token,id,npc,0);
        Check(repeated.Reward?.Gil==q.Rewards.Gil && repeated.Reward.Exp==answer.Reward!.Exp, "receipt");
        Check(!service.QuestComplete(Op(id),id,npc,0).Accepted, "duplicate payout");
        Check(service.QuestAccept(Op(id),id,q.IssuerNpc).Reason=="already-completed", "closed");
        closed.Add(id);
    }
    var state = service.GetQuestSnapshot(Op(id));
    var gil = service.GetInventorySnapshot(Op(id)).Gil-initial[id];
    Check(gil==(op=="accept"?0:q.Rewards.Gil), "single payment");
    Emit(new { answer, state, gil, character=acceptance[id].CharacterId, acceptance=acceptance[id].Id });
}
Check(closed.SetEquals(expected) && reached204, "incomplete probe");
