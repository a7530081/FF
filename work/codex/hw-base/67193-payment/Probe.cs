#nullable enable
using Reimagined.Runs;
using System.Text.Json;
using R=Reimagined.Runs.RunService;
using T=Reimagined.Runs.BattleTransition;


var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var key=new R.RouteKey("offline","10",67193,9);
var plan=T.Find(67193)!;
int checks=0,denied=0,paid=0,full=0,conflicts=0,serial=0;
void Check(bool ok){if(!ok)throw new InvalidDataException($"check {checks}");checks++;}
var win=new T.Event(key,1,1012416,4,plan.Family,112,422,485,555,"ask","won",true,true,true,false,true,true,null,null);
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int[] awards=[10614,10632,10644,10650,5667];
var path=new R.UplandHistory(win,5860084,2,399,0,false,true,true,"report",555,399,true,
    1012418,5860088,5,7,0,false,true,true,false,false);
Operation Op()=>new($"case-{++serial}","offline","10");
R Open(int pick,bool packed=false)
{
    var service=new R(jobs,Path.GetFullPath($"synthetic-{pick}-{packed}.json"));
    service.AttachItems(items,starter);
    service.AttachQuests(book);
    return service;
}
void Ready(R svc)
{
    svc.CreateCharacter(Op(),"GLA");
    Check(!svc.QuestAccept(Op(),67193,1012097).Accepted);
    svc.BeforeContactChain(Op(),67192,58);
    Check(!svc.QuestAccept(Op(),67193,1012418).Accepted);
    Check(svc.QuestAccept(Op(),67193,1012097).Entry?.Seq==1);
    Check(!svc.QuestComplete(Op(),67193,1012097,0).Accepted);
}
void Same(R svc,InventorySnapshot start)
{
    var now=svc.GetInventorySnapshot(Op());
    Check(now.Gil==start.Gil && now.Slots.SequenceEqual(start.Slots));
    Check(svc.GetQuestSnapshot(Op()).Active.Single().Seq==1);
}
for(int pick=0;pick<5;pick++)
{
    var claim=new R.UplandClaim(key,555,"report","claim",1012097,5864082,478,7,9,pick,awards[pick],
        pick<4,true,true,true,true,false);
    var host=new R.UplandLedger(path,claim,true,true,true,true,true);
    using(var svc=Open(pick,true))
    {
        Ready(svc);
        svc.NoSpace(Op(),claim.Item);
        var packed=svc.GetInventorySnapshot(Op());
        var ack=svc.UplandSettlement(Op(),key,"claim",pick,_=>host,true);
        Check(!ack.Accepted && ack.Reason=="reward-bag-full");
        Same(svc,packed);
        full++;
    }
    InventorySnapshot start;
    var ticket=Op();
    using(var svc=Open(pick))
    {
        Ready(svc);
        start=svc.GetInventorySnapshot(Op());
        void Reject(R.UplandLedger? bad,int? choice=null)
        {
            var no=svc.UplandSettlement(Op(),key,bad?.Claim.EventId??"claim",choice??pick,_=>bad,true);
            Check(!no.Accepted && no.Reward==null && !no.Cleared);
            denied++;
        }
        Reject(null);
        Reject(host,-1);Reject(host,5);Reject(host,(pick+1)%5);
        foreach(var bad in new[]{claim with {Hq=pick>=4},claim with {Hq=null},claim with {Item=1},
            claim with {Scene=33},claim with {Slot=13},claim with {Npc=1012418},claim with {LevelRow=5855012},
            claim with {Territory=145},claim with {InRange=null},claim with {Dispatched=false},
            claim with {Cancelled=true},claim with {RewardAccepted=false},claim with {Completed=null},
            claim with {Instance=556},claim with {EventId="report"},claim with {EventId="ask"},
            claim with {Previous="orders"},claim with {Key=key with {Attempt=8}}})Reject(host with {Claim=bad});
        foreach(var bad in new[]{host with {Unspent=false},host with {Ordered=null},host with {OfferVerified=false},
            host with {CurrentAttempt=null},host with {ClassEligible=false},
            host with {Path=path with {Victory=win with {Won=false}}},
            host with {Path=path with {Consumed=true}},
            host with {Path=path with {BattleNpcLevel=5864081}},
            host with {Path=path with {EntrySlot=3}},
            host with {Path=path with {EntrySlot=3,BattleNpcLevel=5860158,Victory=win with {Target=2005422}}},
            host with {Path=path with {AfterBit=true}},
            host with {Path=path with {AfterAL=1}},
            host with {Path=path with {Cancelled=true}},
            host with {Path=path with {ReportLevel=5860084}},
            host with {Path=path with {Scene=6}},
            host with {Path=path with {Arrived=false}},
            host with {Path=path with {Instance=557}}})Reject(bad);
        Same(svc,start);
        var file=Path.GetFullPath($"synthetic-{pick}-False.json");
        var bytes=File.ReadAllBytes(file);
        Check(svc.UplandSettlement(ticket,key,"claim",pick,_=>throw new Exception("off read")).Reason=="off");
        Check(bytes.SequenceEqual(File.ReadAllBytes(file)));
        var ok=svc.UplandSettlement(ticket,key,"claim",pick,_=>host,true);
        Check(ok.Accepted && ok.Cleared && ok.Reward?.Gil==760 && ok.Reward.Exp>0 &&
              ok.Reward.Items.SequenceEqual([new QuestRewardItemDef(claim.Item,1)]) &&
              ok.Reward.Changed.Any(s=>s.ItemId==claim.Item && s.Hq==(pick<4)));
        paid++;
    }
    using(var svc=Open(pick))
    {
        Check(svc.UplandSettlement(ticket,key,"claim",pick,_=>null,true).Accepted);
        try
        {
            svc.UplandSettlement(ticket,key,"claim",(pick+1)%5,_=>host,true);
            throw new InvalidDataException("choice changed");
        }
        catch(RuleException ex) when(ex.Code=="operation-conflict"){conflicts++;}
        Check(!svc.UplandSettlement(Op(),key,"claim",pick,_=>host,true).Accepted);
        Check(!svc.QuestComplete(Op(),67193,1012097,pick).Accepted);
        var now=svc.GetInventorySnapshot(Op());
        Check(now.Gil==start.Gil+760);
        foreach(int item in awards)
        {
            var slots=now.Slots.Where(x=>x.ItemId==item);
            Check(slots.All(x=>x.Hq==(pick<4)) && slots.Sum(x=>x.Quantity)==(item==claim.Item?1:0));
        }
        var final=svc.GetQuestSnapshot(Op());
        Check(final.Completed.Contains(67193) && final.Active.Count==0);
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,conflicts,full}));
