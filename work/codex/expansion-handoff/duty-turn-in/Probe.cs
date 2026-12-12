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
var wind=new CurrentFlight("config/travel/flight.json",seals,travel.WithNativeCurrentTerritories(seals,true),true);
int serial=0,checks=0,held=0,winds=0,crossZone=0,paidCount=0,choices=0,withFixed=0,denied=0,returns=0;
var paths=new List<object>();
Operation Op()=>new($"op-{++serial}","offline","10");
int Amount(InventorySnapshot s,int id)=>s.Slots.Where(a=>a.ItemId==id).Sum(x=>x.Quantity);
foreach(var c in JsonSerializer.Deserialize<Case[]>(File.ReadAllBytes("cases.json"),new JsonSerializerOptions(JsonSerializerDefaults.Web))!)
{
    int id=c.Quest;
    var q=book.Find(id)!;
    var rw=q.Rewards;
    int Attuned(RunService svc)
    {
        if(c.Wind==0) return 0;
        var ch=svc.ListCharacters("offline").Single(x=>x.CharacterId=="10");
        var w=wind.Progress(ch,c.Wind)!;
        if(w.Required!=c.Required || ch.AttunedAetherCurrentIds.Count!=0 ||
            wind.AreaAllowsFlight(ch,c.Wind,false)!=false ||
            (c.Wind!=c.ReceiverArea && wind.Progress(ch,c.ReceiverArea) is {Attuned:>0}))
            throw new InvalidDataException("flight "+id);
        return w.Attuned;
    }
    foreach(int pick in (!c.Eligible || rw.OptionalItems.Count==0 ? new[]{-1} : Enumerable.Range(0,rw.OptionalItems.Count)))
    {
        void Check(bool ok,string why){if(!ok) throw new InvalidDataException($"{id}/{pick} {why}");checks++;}
        var a=new S.Active("offline","10",id,21,1000+c.Cfc);
        var ticket=new S.Ticket(a,c.Stage,c.Cfc,c.Content,c.Zone);
        var outcome=new S.Result(ticket,ticket,ticket,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",c.Slot,true,true,false);
        var p=new T.Proof(ticket,255,c.ReceiverSlot,c.Npc,c.ReceiverArea,c.Level,c.Scene,c.NeedsZero?0:null,true,true,true,true,pick);
        RunService Open()
        {
            var svc=new RunService(jobs,Path.GetFullPath($"case-{id}-{pick}.json"));
            svc.AttachItems(items,starter);
            svc.AttachQuests(book);
            return svc;
        }
        InventorySnapshot start;
        using(var svc=Open())
        {
            svc.CreateCharacter(Op(),"GLA");
            svc.AtLastDuty(Op(),id,c.Stage);
            start=svc.GetInventorySnapshot(Op());
            Check(!svc.StoryDutyReward(Op(),a,p,true).Accepted,"before win");
            Check(Attuned(svc)==0,"before current");
            var win=svc.StoryDutyWon(Op(),a,outcome,true);
            Check(win.Accepted,"win "+win.Reason);
            if(c.Area!=null)
            {
                Check(!svc.StoryDutyReward(Op(),a,p,true).Accepted,"before return");
                var arrival=new S.Arrival(a,c.Stage+1,c.AreaSlot!.Value,1,5020000,c.Area.Value,1,false,true,c.Zero?0:null);
                var dest=svc.StoryDutyReturned(Op(),a,win.Checkpoint,arrival,true);
                Check(dest.Accepted && dest.Entry?.Seq==255,"arrival "+dest.Reason);
                returns++;
            }
            else Check(win.Entry?.Seq==255,"direct");
        }
        var expected=rw.Items.Concat(pick<0 ? [] : new[]{rw.OptionalItems[pick]}).ToArray();
        var claim=Op();
        using(var svc=Open())
        {
            Check(svc.GetQuestSnapshot(Op()).Active.Single().Seq==255 && Attuned(svc)==0,"ready");
            Check(!svc.StoryDutyReward(Op(),a,p).Accepted,"off");
            if(!c.Eligible)
            {
                var forged=p with {Choice=rw.OptionalItems.Count>0?0:-1};
                Check(!T.Allows(Op(),a,q,forged,true) && !svc.StoryDutyReward(Op(),a,forged,true).Accepted,"unsupported");
                held++;
            }
            else
            {
                Check(T.Allows(Op(),a,q,p,true),$"binding {q.ReceiverTerritory} {q.ReceiverNpc}");
                var bad=new List<T.Proof>{
                    p with {Last=ticket with {Session=a with {Owner="other"}}},
                    p with {Last=ticket with {Session=a with {Actor="11"}}},
                    p with {Last=ticket with {Session=a with {Attempt=22}}},
                    p with {Last=ticket with {Session=a with {Instance=42}}},
                    p with {Last=ticket with {Session=a with {Quest=id+1}}},
                    p with {Last=ticket with {Cfc=c.Cfc+1}},p with {Last=ticket with {Stage=c.Stage+1}},
                    p with {Last=ticket with {Content=c.Content+1}},p with {Last=ticket with {Zone=c.Zone+1}},
                    p with {Stage=c.Stage},p with {Slot=c.ReceiverSlot+1},p with {Npc=c.Npc+1},
                    p with {Area=c.ReceiverArea+1},p with {Level=c.Level+1},p with {Scene=c.Scene+1},
                    p with {ReachedReport=false},p with {ReachedReport=null},p with {Dispatched=false},p with {Dispatched=null},
                    p with {RewardAccepted=false},p with {RewardAccepted=null},p with {Completed=false},p with {Completed=null},
                    p with {Choice=rw.OptionalItems.Count},p with {Choice=-2}
                };
                if(pick>=0)bad.Add(p with {Choice=-1});
                if(c.NeedsZero)bad.AddRange([p with {SeqZero=null},p with {SeqZero=255},p with {SeqZero=-1},p with {SeqZero=256}]);
                foreach(var wrong in bad)
                {
                    Check(!svc.StoryDutyReward(Op(),a,wrong,true).Accepted,"bad proof");
                    denied++;
                }
                Check(svc.GetInventorySnapshot(Op()).Gil==start.Gil && Attuned(svc)==0,"unconfirmed payment");
                var ack=svc.StoryDutyReward(claim,a,p,true);
                Check(ack.Accepted && ack.Cleared && ack.Reward?.Gil==rw.Gil,"reward "+ack.Reason);
                Check(ack.Reward!.Items.SequenceEqual(expected) && !ack.Reward.Notes.Any(x=>x.Contains("skipped")),"items");
                Check(svc.StoryDutyReward(claim,a,p,true).Accepted,"retry");
                if(pick>=0){choices++; if(rw.OptionalItems.Count>1)
                {
                    try{svc.StoryDutyReward(claim,a,p with {Choice=(pick+1)%rw.OptionalItems.Count},true);Check(false,"choice changed");}
                    catch(RuleException ex){Check(ex.Code=="operation-conflict","choice receipt");}
                }}
                if(rw.Items.Count>0)withFixed++;
                paidCount++;
            }
        }
        using(var svc=Open())
        {
            Check(svc.StoryDutyReward(claim,a,p,true).Accepted==c.Eligible,"reopen retry");
            Check(!svc.StoryDutyReward(Op(),a,p,true).Accepted,"repeat");
            var log=svc.GetQuestSnapshot(Op());
            var inv=svc.GetInventorySnapshot(Op());
            Check(c.Eligible?log.Completed.SequenceEqual([id]) && log.Active.Count==0:
                log.Completed.Count==0 && log.Active.Single().Seq==255,"log");
            long gil=inv.Gil-start.Gil;
            Check(gil==(c.Eligible?rw.Gil:0),"gil");
            foreach(var item in rw.Items.Concat(rw.OptionalItems).Select(x=>x.ItemId).Distinct())
                Check(Amount(inv,item)-Amount(start,item)==(c.Eligible?expected.Where(x=>x.ItemId==item).Sum(x=>x.Count):0),"quantity "+item);
            int gain=Attuned(svc);
            Check(gain==(c.Eligible && c.Wind>0?1:0),"wind");
            winds+=gain;
            if(c.Wind!=c.ReceiverArea)crossZone+=gain;
            paths.Add(new{id,pick,paid=c.Eligible,gil,items=c.Eligible?expected:[],wind=c.Wind,gain});
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,paidCount,choices,withFixed,returns,denied,winds,crossZone,held,paths}));
record Case(int Quest,int Stage,int Cfc,int Content,int Zone,int Slot,int? Area,int? AreaSlot,bool Zero,
    int Npc,int ReceiverSlot,int ReceiverArea,int Level,int Scene,bool NeedsZero,int Wind,int Required,bool Eligible);
