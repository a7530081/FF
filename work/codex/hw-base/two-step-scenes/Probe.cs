using System.Text.Json;
using Reimagined.Runs;

var settings=new JsonSerializerOptions(JsonSerializerDefaults.Web);
void Check(bool condition,string reason) { if(!condition) throw new InvalidDataException(reason); }
void Emit(object row) => Console.WriteLine(JsonSerializer.Serialize(row,settings));
var baseline=QuestCatalog.Load("data/original-client/quests/playable.json");
var catalog=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/candidates.json"));
Check(catalog.Quests.Count==11 && catalog.Quests.Values.All(q=>!catalog.Reachable(q.Id) && baseline.Find(q.Id)==null),"default-off check");
var rules=new QuestRules(catalog);
using var svc=new RunService(JobData.LoadManifest("data/jobs"),Path.GetFullPath("isolated.json"));
svc.AttachQuests(catalog);
svc.AttachItems(ItemCatalog.Load("data/original-client/items/items.json"),StarterData.Load(Environment.CurrentDirectory));
var roles = new Dictionary<int,int>();
int index=0;
Operation New(int id) => new($"op-{++index}","test",$"actor-{id}");
var started=new HashSet<int>();
var initial=new Dictionary<int,InventorySnapshot>();
while(Console.ReadLine() is string line)
{
    using var request=JsonDocument.Parse(line);
    var msg=request.RootElement;
    int id=msg.GetProperty("questId").GetInt32();
    var q=catalog.Find(id)!;
    var op=msg.GetProperty("op").GetString();
    bool full=id is 67286 or 67747 or 67761 or 67796;
    if(op=="initial")
    {
        Check(started.Add(id),"duplicate setup");
        if(full)
        {
            svc.CreateCharacter(New(id),"GLA");
            Check(svc.QuestAccept(New(id),id,q.IssuerNpc).Reason=="level","low level");
            svc.PriorForReplay(New(id),q.Previous.ToArray());
            initial[id]=svc.GetInventorySnapshot(New(id));
            Check(svc.QuestAccept(New(id),id,q.ReceiverNpc).Reason=="wrong-npc","incorrect accept endpoint");
            Emit(svc.GetQuestSnapshot(New(id)));
        }
        else
        {
            // The pure QuestRules path is deliberately stopped before any mutation of a service character.
            var craft=id==67087;
            var log=new ClientQuestLog();
            log.Completed.UnionWith(q.Previous);
            var role=craft?8:19;
            var job=craft?"CRP":"PLD";
            Check(rules.AcceptBlock(log,q,job,60,role)==null,"preview prerequisites");
            Emit(new QuestSnapshot([],log.Completed.ToList(),[],60,job,role));
            roles.Add(id,role);
        }
        continue;
    }
    int npc=msg.GetProperty("npc").GetInt32();
    Check(started.Contains(id) && msg.GetProperty("type").GetString()=="quest-op","invalid operation");
    if(!full)
    {
        // Verify scene 2 can be reached using the pure phase transition. Never grant the extra effect.
        Check(op=="accept" && npc==q.IssuerNpc,"preview only");
        var log=new ClientQuestLog();
        log.Completed.UnionWith(q.Previous);
        var role=roles[id];
        var view=rules.Accept(log,q,role).Entry;
        Check(view.Seq==255 && rules.CompleteBlock(log,q,q.ReceiverNpc)==null,"preview phase");
        Emit(new { answer=new { questId=id, accepted=true, entry=view },
                   state=new QuestSnapshot([view],log.Completed.ToList(),[],60,role==8?"CRP":"PLD",role) });
        continue;
    }
    var token=New(id);
    QuestOutcome answer;
    if(op=="accept")
    {
        Check(npc==q.IssuerNpc,"issuer");
        answer=svc.QuestAccept(token,id,npc);
        Check(answer.Accepted && answer.Entry?.Seq==255 && svc.QuestAccept(token,id,npc).Entry?.Seq==255,"accept/replay");
        Check(svc.QuestAccept(New(id),id,npc).Reason=="already-active","duplicate");
    }
    else
    {
        Check(op=="complete" && npc==q.ReceiverNpc && msg.GetProperty("choice").GetInt32()==0,"receiver");
        Check(svc.QuestComplete(New(id),id,q.IssuerNpc,0).Reason=="wrong-npc","incorrect report endpoint");
        answer=svc.QuestComplete(token,id,npc,0);
        Check(answer.Accepted && answer.Reward?.Gil==q.Rewards.Gil && answer.Reward.Items.SequenceEqual(q.Rewards.Items),"payout");
        Check(svc.QuestComplete(token,id,npc,0).Reward?.Gil==q.Rewards.Gil,"receipt");
        Check(!svc.QuestComplete(New(id),id,npc,0).Accepted,"double pay");
    }
    var inv=svc.GetInventorySnapshot(New(id));
    long gil=inv.Gil-initial[id].Gil;
    Check(gil==(op=="accept"?0:q.Rewards.Gil),"gil balance");
    int Count(InventorySnapshot x,int item) => x.Slots.Where(s=>s.ItemId==item).Sum(s=>s.Quantity);
    var items=q.Rewards.Items.ToDictionary(i=>i.ItemId,i=>Count(inv,i.ItemId)-Count(initial[id],i.ItemId));
    foreach(var item in q.Rewards.Items) Check(items[item.ItemId]==(op=="accept"?0:item.Count),"item balance");
    Emit(new {answer,state=svc.GetQuestSnapshot(New(id)),gil,items});
}
Check(started.Count==11 && initial.Count==4,"incomplete suite");
