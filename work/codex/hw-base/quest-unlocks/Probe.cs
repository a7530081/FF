using System.Text.Json;
using Reimagined.Runs;

var options=new JsonSerializerOptions(JsonSerializerDefaults.Web);
void Check(bool ok,string msg) { if(!ok) throw new InvalidDataException(msg); }
void Emit(object x) => Console.WriteLine(JsonSerializer.Serialize(x,options));
var data=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/effects.json"));
var ids=data.Quests.Keys.ToHashSet();
Check(ids.SetEquals([67644,67739,67790,67825,67876,67928]),"subset");
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
RunService Session()
{
    var s=new RunService(jobs,Path.GetFullPath("temporary.json"));
    s.AttachQuests(data);
    s.AttachItems(items,starter);
    return s;
}
int count=0;
Operation New(int id) => new($"op-{++count}","test",$"character-{id}");
var balances=new Dictionary<int,long>();
var signals=new Dictionary<int,OptionalQuestEffect>();
using(var svc=Session())
{
    svc.CreateCharacter(New(0),"GLA");
    foreach(int id in ids)
    {
        var sample=new Career { ClientQuests=new ClientQuestLog() };
        var log=sample.ClientQuests;
        log.Completed.Add(id);
        Check(OptionalQuestEffects.FromCareer(sample,id,true)==null,"unpaid");
        log.Completed.Clear();
        sample.RewardedQuestIds.Add(id);
        Check(OptionalQuestEffects.FromCareer(sample,id,true)==null,"payment without completion");
        log.Completed.Add(id);
        log.Active[id]=new QuestProgress { Seq=255 };
        Check(OptionalQuestEffects.FromCareer(sample,id,true)==null,"contradictory log");
        log.Active.Clear();
        Check(OptionalQuestEffects.FromCareer(sample,id)==null,"default on");
        var v=OptionalQuestEffects.FromCareer(sample,id,true)!;
        Check(v.Quest==id,"unknown effect");
        bool Duty(int i,int c,int t) => OptionalQuestEffects.HasDutySignal(sample,id,i,c,t,true);
        bool Other(int r) => OptionalQuestEffects.HasOtherSignal(sample,id,r,true);
        Check(!Other(0) && !Other(8) && !Duty(0,0,0),"unbound signal");
        if(id==67928) Check(Other(7) && !Duty(30025,116,449),"reward type");
        else Check(!Other(7) && Duty(v.Instance,v.Cfc,v.Territory)
                   && !Duty(v.Instance+1,v.Cfc,v.Territory) && !Duty(v.Instance,v.Cfc+1,v.Territory)
                   && !Duty(v.Instance,v.Cfc,v.Territory+1),"wrong duty identity");
    }
    while(Console.ReadLine() is string line)
    {
        using var request=JsonDocument.Parse(line);
        var r=request.RootElement;
        int id=r.GetProperty("questId").GetInt32();
        var q=data.Find(id)!;
        var op=r.GetProperty("op").GetString();
        if(op=="initial")
        {
            Check(!data.Reachable(id),"baseline must be disabled");
            svc.CreateCharacter(New(id),"GLA");
            svc.PriorForReplay(New(id),q.Previous.ToArray());
            balances.Add(id,svc.GetInventorySnapshot(New(id)).Gil);
            Check(svc.InspectReplay(New(id),id,true)==null,"before acceptance");
            Emit(svc.GetQuestSnapshot(New(id)));
            continue;
        }
        int actor=r.GetProperty("npc").GetInt32();
        Check(r.GetProperty("type").GetString()=="quest-op","unexpected message");
        var receipt=New(id);
        QuestOutcome answer;
        OptionalQuestEffect? signal=null;
        if(op=="accept")
        {
            Check(actor==q.IssuerNpc,"issuer");
            answer=svc.QuestAccept(receipt,id,actor);
            Check(answer.Accepted && answer.Entry?.Seq==255 && answer.Reward==null,"accept");
            Check(svc.InspectReplay(New(id),id,true)==null,"premature");
        }
        else
        {
            Check(op=="complete" && actor==q.ReceiverNpc && r.GetProperty("choice").GetInt32()==0,"receiver");
            Check(!svc.QuestComplete(New(id),id,q.IssuerNpc,0).Accepted && svc.InspectReplay(New(id),id,true)==null,"wrong receiver");
            answer=svc.QuestComplete(receipt,id,actor,0);
            Check(answer.Accepted && answer.Cleared && answer.CompleteFlag && answer.Reward?.Gil==q.Rewards.Gil,"completion");
            Check(svc.InspectReplay(New(id),id)==null && svc.InspectReplay(New(0),id,true)==null,"wrong owner or default");
            signal=svc.InspectReplay(New(id),id,true)!;
            signals.Add(id,signal);
            Check(signal.Quest==id && svc.QuestComplete(receipt,id,actor,0).Accepted,"receipt");
            Check(!svc.QuestComplete(New(id),id,actor,0).Accepted,"double completion");
            Check(signal==svc.InspectReplay(New(id),id,true),"unstable query");
        }
        long gil=svc.GetInventorySnapshot(New(id)).Gil-balances[id];
        Check(gil==(op=="accept"?0:q.Rewards.Gil),"wrong balance");
        Emit(new { answer,state=svc.GetQuestSnapshot(New(id)),signal,gil });
    }
}
Check(signals.Count==6,"incomplete");
using(var svc=Session())
{
    foreach(int i in ids)
    {
        Check(svc.InspectReplay(New(i),i,true)==signals[i],"reload");
        Check(svc.GetInventorySnapshot(New(i)).Gil-balances[i]==data.Find(i)!.Rewards.Gil,"reload balance");
        foreach(int j in ids.Where(x=>x!=i)) Check(svc.InspectReplay(New(i),j,true)==null,"other quest");
    }
}
Emit(new { reload=signals.Count,otherQuestDenied=ids.Count*(ids.Count-1) });
