using System.Text.Json;
using Reimagined.Runs;
using S=Reimagined.Runs.StoryDuty;
using T=Reimagined.Runs.DutyTurnIn;
var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
var travel=TravelCatalog.Load("data/original-client/travel");
const string seals="data/original-client/proposals/flight-currents/seals.json";
var currents=new CurrentFlight("config/travel/flight.json",seals,travel.WithNativeCurrentTerritories(seals,true),true);
var opts=new JsonSerializerOptions(JsonSerializerDefaults.Web);
var plans=JsonSerializer.Deserialize<Plan[]>(File.ReadAllBytes("rewards.json"),opts)!.ToDictionary(p=>p.Id);
int serial=0,checks=0,paid=0,wrongBefore=0,hq=0,wind=0,held=0,noSpace=0;
var paths=new List<object>();
void Check(bool ok,string label){if(!ok)throw new InvalidDataException(label);checks++;}
Operation Op()=>new($"check-{++serial}","offline","10");
long Qty(InventorySnapshot s,int item,bool high)=>s.Slots.Where(x=>x.ItemId==item && x.Hq==high).Sum(x=>x.Quantity);
foreach(var c in JsonSerializer.Deserialize<Case[]>(File.ReadAllBytes("cases.json"),opts)!)
{
    var id=c.Quest;
    var plan=plans.GetValueOrDefault(id);
    var optional=plan?.OptionalItems??[];
    Check(c.Eligible==(plan?.Original==true),"scope");
    var a=new S.Active("offline","10",id,21,1000+c.Cfc);
    var t=new S.Ticket(a,c.Stage,c.Cfc,c.Content,c.Zone);
    var e=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",c.Slot,true,true,false);
    foreach(int pick in (optional.Length==0 ? new[]{-1} : Enumerable.Range(0,optional.Length)))
    {
        var p=new T.Proof(t,255,c.ReceiverSlot,c.Npc,c.ReceiverArea,c.Level,c.Scene,c.NeedsZero?0:null,true,true,true,true,pick);
        RunService Open(string mode)
        {
            var svc=new RunService(jobs,Path.GetFullPath($"{mode}-{id}-{pick}.json"));
            svc.AttachItems(items,starter);
            svc.AttachQuests(book);
            return svc;
        }
        void Ready(RunService svc)
        {
            svc.CreateCharacter(Op(),"GLA");
            svc.AtLastDuty(Op(),id,c.Stage);
            Check(!svc.QualityDutyReward(Op(),a,p,true).Accepted,"before stage");
            var result=svc.StoryDutyWon(Op(),a,e,true);
            Check(result.Accepted,"win "+id);
            if(c.Area!=null)
            {
                var z=new S.Arrival(a,c.Stage+1,c.AreaSlot!.Value,1,5020000,c.Area.Value,1,false,true,c.Zero?0:null);
                Check(svc.StoryDutyReturned(Op(),a,result.Checkpoint,z,true).Accepted,"back");
            }
            Check(svc.GetQuestSnapshot(Op()).Active.Single().Seq==255,"report");
        }
        if(!c.Eligible)
        {
            using var svc=Open("hold");
            Ready(svc);
            Check(!svc.QualityDutyReward(Op(),a,p,true).Accepted && !svc.GetQuestSnapshot(Op()).Completed.Any(),"open");
            held++;
            continue;
        }
        Award[] expected=plan!.Items.Concat(pick<0?Array.Empty<Award>():[optional[pick]]).ToArray();
        if(expected.Any(line=>line.Hq))
        {
            var line=expected.Single();
            using(var old=Open("control"))
            {
                Ready(old);
                Check(old.StoryDutyReward(Op(),a,p,true).Accepted,"legacy");
            }
            using(var old=Open("control"))
            {
                var inventory=old.GetInventorySnapshot(Op());
                Check(Qty(inventory,line.Item,false)==line.Count && Qty(inventory,line.Item,true)==0,"previous route "+id);
                wrongBefore++;
            }
            using(var full=Open("full"))
            {
                Ready(full);
                full.NoSpace(Op(),line.Item);
                var before=full.GetInventorySnapshot(Op());
                var ack=full.QualityDutyReward(Op(),a,p,true);
                Check(!ack.Accepted && ack.Reason=="reward-bag-full","expected full "+id+" "+ack.Reason);
                var after=full.GetInventorySnapshot(Op());
                Check(after.Gil==before.Gil && after.Slots.SequenceEqual(before.Slots),"no partial payment");
                Check(full.GetQuestSnapshot(Op()).Active.Single().Seq==255,"held full");
                noSpace++;
            }
        }
        InventorySnapshot start;
        var claim=Op();
        using(var svc=Open("new"))
        {
            Ready(svc);
            start=svc.GetInventorySnapshot(Op());
            Check(!svc.QualityDutyReward(Op(),a,p).Accepted,"off");
            Check(!svc.QualityDutyReward(Op(),a,p with {RewardAccepted=false},true).Accepted,"decline");
            Check(!svc.QualityDutyReward(Op(),a,p with {Choice=optional.Length},true).Accepted,"out of range");
            var reply=svc.QualityDutyReward(claim,a,p,true);
            Check(reply.Accepted && reply.Cleared && reply.Reward?.Gil==plan.Gil,"new "+id+" "+reply.Reason);
            foreach(var line in expected)
                Check(reply.Reward!.Changed.Any(x=>x.ItemId==line.Item && x.Hq==line.Hq),"wrong slot "+id);
            Check(!svc.QualityDutyReward(claim,a,p with {Last=t with {Session=a with {Attempt=22}}},true).Accepted,"wrong session");
            if(optional.Length>1)
            {
                try{svc.QualityDutyReward(claim,a,p with {Choice=(pick+1)%optional.Length},true);Check(false,"changed choice");}
                catch(RuleException ex){Check(ex.Code=="operation-conflict","receipt");}
            }
        }
        using(var svc=Open("new"))
        {
            Check(svc.QualityDutyReward(claim,a,p,true).Accepted && !svc.QualityDutyReward(Op(),a,p,true).Accepted,"repeat");
            var now=svc.GetInventorySnapshot(Op());
            Check(now.Gil-start.Gil==plan.Gil && svc.GetQuestSnapshot(Op()).Completed.SequenceEqual([id]),"net");
            foreach(var item in plan.Items.Concat(optional).Select(x=>x.Item).Distinct())
                foreach(bool high in new[]{true,false})
                    Check(Qty(now,item,high)-Qty(start,item,high)==expected.Where(l=>l.Item==item && l.Hq==high).Sum(l=>l.Count),
                        $"quality {id}/{pick}/{item}");
            if(c.Wind>0)
            {
                var ch=svc.ListCharacters("offline").Single(x=>x.CharacterId=="10");
                Check(currents.Progress(ch,c.Wind)?.Attuned==1 && !ch.AttunedAetherCurrentIds.Any(),"wind");
                wind++;
            }
            if(expected.Any(x=>x.Hq))hq++;
            paid++;
            paths.Add(new{id,pick,expected});
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,paid,hq,wrongBefore,wind,held,noSpace,paths}));
record Award(int Item,int Count,bool Hq);
record Plan(int Id,long Gil,int Exp,bool Original,Award[] Items,Award[] OptionalItems);
record Case(int Quest,int Stage,int Cfc,int Content,int Zone,int Slot,int? Area,int? AreaSlot,bool Zero,
    int Npc,int ReceiverSlot,int ReceiverArea,int Level,int Scene,bool NeedsZero,int Wind,int Required,bool Eligible);
