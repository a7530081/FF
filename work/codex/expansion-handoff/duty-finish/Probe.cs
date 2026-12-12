using System.Text.Json;
using Reimagined.Runs;
using F=Reimagined.Runs.FinalDuty;

var catalog=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
var travel=TravelCatalog.Load("data/original-client/travel");
const string seals="data/original-client/proposals/flight-currents/seals.json";
var wind=new CurrentFlight("config/travel/flight.json",seals,travel.WithNativeCurrentTerritories(seals,true),true);
int checks=0,serial=0;
var result=new List<object>();
const string owner="10";
Operation Op()=>new($"op-{++serial}","synthetic",owner);
void Test(bool ok,string why){if(!ok)throw new InvalidOperationException(why);checks++;}
foreach(var f in JsonSerializer.Deserialize<Case[]>(File.ReadAllBytes("cases.json"),new JsonSerializerOptions(JsonSerializerDefaults.Web))!)
{
    int id=f.Quest;
    var q=catalog.Find(id)!;
    var next=catalog.Find(id+1)!;
    var t=new F.Ticket(owner,21,id,f.Stage,108,f.Cfc,f.Content,f.Zone);
    var e=new F.Observation(t,t,t,f.Slot,true,true,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",false);
    var turn=new F.TurnIn(owner,21,id,255,f.ReceiverSlot,f.Npc,f.Area,f.Level,f.Scene,true,true,true,0);
    Test(q.ReceiverNpc==f.Npc && q.Rewards.Gil==f.Gil && !q.Rewards.Items.Any() && !q.Rewards.OptionalItems.Any(),"reward");
    Test(q.NextSeq(f.Stage)==255 && next.Previous.SequenceEqual([id]),"sequence");
    var log=new ClientQuestLog();
    log.Active[id]=new QuestProgress{Seq=f.Stage,AcceptJob=19};
    Test(!new QuestRules(catalog).DutyCleared(log,f.Cfc).Any() && log.Active[id].Seq==f.Stage,"bare cfc");
    RunService Open()
    {
        var svc=new RunService(jobs,Path.GetFullPath($"fixture-{id}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(catalog);
        return svc;
    }
    int Wind(RunService svc)
    {
        var c=svc.ListCharacters("synthetic").Single(x=>x.CharacterId==owner);
        var s=wind.Progress(c,814)!;
        Test(s.Required==9 && wind.AreaAllowsFlight(c,814,false)==false && !c.AttunedAetherCurrentIds.Contains(2818233),"wrong flight");
        return s.Attuned;
    }
    int bad=0,wrong=0;
    long start;
    using(var svc=Open())
    {
        svc.CreateCharacter(Op(),"GLA");
        svc.AtLastDuty(Op(),id,f.Stage);
        start=svc.GetInventorySnapshot(Op()).Gil;
        Test(Wind(svc)==0,"early current");
        Test(!svc.QuestComplete(Op(),id,f.Npc,-1).Accepted,"early completion");
        Test(!svc.FinalDutyReward(Op(),id,21,turn,true).Accepted,"verified too early");
        Test(!svc.QuestAccept(Op(),next.Id,next.IssuerNpc).Accepted,"early follow");
        Test(!svc.FinalDutyObserved(Op(),id,21,108,e).Accepted,"default");
        foreach(var v in new[]{
            e with {Won=false},e with {Won=null},e with {Flag1=true},e with {Flag1=null},
            e with {Slot=f.Slot+1},e with {Family="QUESTBATTLE"},e with {Dispatched=null},e with {Dispatched=false},
            e with {Registered=t with {Owner="other"}},e with {Entered=t with {Instance=107}},
            e with {Result=t with {Quest=id-1}},e with {Result=t with {Stage=f.Stage-1}},
            e with {Result=t with {Attempt=20}},e with {Result=t with {Cfc=659}},
            e with {Result=t with {Content=70}},e with {Result=t with {Zone=822}}
        })
        {
            Test(!svc.FinalDutyObserved(Op(),id,21,108,v,true).Accepted,"bad victory");
            Test(svc.GetQuestSnapshot(Op()).Active.Single().Seq==f.Stage,"unexpected movement");
            bad++;
        }
        var op=Op();
        var ack=svc.FinalDutyObserved(op,id,21,108,e,true);
        Test(ack.Accepted && ack.Entry?.Seq==255,"verified duty "+ack.Reason);
        Test(svc.FinalDutyObserved(op,id,21,108,e,true).Accepted,"same op");
        Test(!svc.FinalDutyObserved(Op(),id,21,108,e,true).Accepted,"duplicate");
    }
    using(var svc=Open())
    {
        int stage=svc.GetQuestSnapshot(Op()).Active.Single().Seq;
        Test(stage==255 && Wind(svc)==0,"resume");
        Test(!svc.QuestComplete(Op(),id,f.Npc+1,-1).Accepted,"nearby npc");
        Test(!F.Confirmed(owner,21,id,stage,turn),"off");
        Test(!svc.FinalDutyReward(Op(),id,21,turn).Accepted,"disabled reward");
        foreach(var v in new[]{
            turn with {Owner="other"},turn with {Attempt=22},turn with {Quest=id-1},turn with {Stage=f.Stage},
            turn with {Slot=f.ReceiverSlot+1},turn with {Npc=f.Npc+1},turn with {Territory=f.Area+1},
            turn with {Level=f.Level+1},turn with {Scene=f.Scene+1},turn with {Dispatched=false},
            turn with {RewardAccepted=false},turn with {Completed=false},turn with {SeqZero=null},
            turn with {SeqZero=255},turn with {SeqZero=-1},turn with {SeqZero=256}
        })
        {
            Test(!F.Confirmed(owner,21,id,stage,v,true),"wrong proof");
            Test(!svc.FinalDutyReward(Op(),id,21,v,true).Accepted,"paid on missing proof");
            wrong++;
        }
        Test(svc.GetInventorySnapshot(Op()).Gil==start,"early pay");
        Test(F.Confirmed(owner,21,id,stage,turn,true),"receiver");
        var op=Op();
        var paid=svc.FinalDutyReward(op,id,21,turn,true);
        Test(paid.Accepted && paid.Cleared && paid.Reward?.Gil==f.Gil,"turn-in "+paid.Reason);
        Test(svc.FinalDutyReward(op,id,21,turn,true).Accepted && !svc.FinalDutyReward(Op(),id,21,turn,true).Accepted,"retry");
    }
    using(var svc=Open())
    {
        var change=svc.GetInventorySnapshot(Op()).Gil-start;
        int attuned=Wind(svc);
        Test(change==f.Gil && attuned==(id==69179?1:0),"paid wrong total");
        var state=svc.GetQuestSnapshot(Op());
        Test(state.Completed.SequenceEqual([id]) && !state.Active.Any(),"terminal state");
        var admit=svc.QuestAccept(Op(),next.Id,next.IssuerNpc);
        Test(admit.Accepted,"following "+admit.Reason);
        result.Add(new {id,f.Stage,bad,wrong,change,attuned,next=next.Id});
    }
}
Console.WriteLine(JsonSerializer.Serialize(new {checks,result}));
record Case(int Quest,int Stage,int Cfc,int Content,int Zone,int Slot,int ReceiverSlot,int Npc,int Area,int Level,int Scene,long Gil);
