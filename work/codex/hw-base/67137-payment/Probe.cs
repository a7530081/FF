#nullable enable
using Reimagined.Runs;
using System.Text.Json;
using R=Reimagined.Runs.RunService;
using T=Reimagined.Runs.BattleTransition;
using S=Reimagined.Runs.SnowfieldReturn;
using D=Reimagined.Runs.RaubahnDialogue;

var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var key=new R.RouteKey("offline","10",67137,9);
var plan=T.Find(67137)!;
int checks=0,denied=0,paid=0,full=0,conflicts=0,serial=0;
void Check(bool ok){if(!ok)throw new InvalidDataException($"check {checks}");checks++;}
var win=new T.Event(key,1,1013028,8,plan.Family,106,400,460,555,"ask","won",true,true,true,false,true,true,null,null);
var keys=JsonSerializer.Deserialize<Dictionary<string,string[]>>(File.ReadAllText("lines.json"))!;
var cast=new D.Cast(5889540,5855011,1013070,5852818,1013024,1011896,1008181,1010832,1012450,true);
D.Receipt Arrive(int stage,string id,string previous,int scene,int[] films)
{
    var p=S.Find(67137,stage)!;
    var e=new S.Visit(key,stage,5020000,p.Slot,p.Area,p.Marker,0,555,"won",id,true,true,true,true,false);
    return new(key,stage,555,"won",id,previous,scene,films,true,true,true,new S.Ledger(win,e,false,true,true),null);
}
D.Receipt[] route=[
    Arrive(2,"east","won",15,[801,802]),
    new(key,3,555,"won","report","east",16,[],true,true,null,null,
        new D.Talk(1013071,5855012,145,13,0,false,true,true,true,false,keys["16"],cast)),
    new(key,4,555,"won","orders","report",19,[],true,true,null,null,
        new D.Talk(1013031,5855113,145,16,0,false,true,true,true,false,keys["19"],null)),
    Arrive(5,"sands","orders",26,[803])
];

var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int[] awards=[10982,11006,11030,11054,11078];
var path=new D.Snapshot(win,route.Take(3).ToArray(),route[3],true,true,false,true);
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
    Check(!svc.QuestAccept(Op(),67137,1013028).Accepted);
    svc.Ready67137(Op());
    Check(!svc.QuestAccept(Op(),67137,1013038).Accepted);
    Check(svc.QuestAccept(Op(),67137,1013028).Entry?.Seq==1);
    Check(!svc.QuestComplete(Op(),67137,1013038,0).Accepted);
}
void Same(R svc,InventorySnapshot start)
{
    var now=svc.GetInventorySnapshot(Op());
    Check(now.Gil==start.Gil && now.Slots.SequenceEqual(start.Slots));
    Check(svc.GetQuestSnapshot(Op()).Active.Single().Seq==1);
}
for(int pick=0;pick<5;pick++)
{
    var claim=new R.RaubahnClaim(key,555,"sands","claim",1013038,5853022,212,31,34,pick,awards[pick],
        true,true,true,true,true,false);
    var host=new R.RaubahnLedger(path,claim,true,true,true,true,true);
    using(var svc=Open(pick,true))
    {
        Ready(svc);
        svc.NoSpace(Op(),claim.Item);
        var packed=svc.GetInventorySnapshot(Op());
        var ack=svc.RaubahnSettlement(Op(),key,"claim",pick,_=>host,true);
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
        void Reject(R.RaubahnLedger? bad,int? choice=null)
        {
            var no=svc.RaubahnSettlement(Op(),key,bad?.Claim.EventId??"claim",choice??pick,_=>bad,true);
            Check(!no.Accepted && no.Reward==null && !no.Cleared);
            denied++;
        }
        Reject(null);
        Reject(host,-1);Reject(host,5);Reject(host,(pick+1)%5);
        foreach(var bad in new[]{claim with {Hq=false},claim with {Hq=null},claim with {Item=1},
            claim with {Scene=33},claim with {Slot=13},claim with {Npc=1013028},claim with {LevelRow=5855012},
            claim with {Territory=145},claim with {InRange=null},claim with {Dispatched=false},
            claim with {Cancelled=true},claim with {RewardAccepted=false},claim with {Completed=null},
            claim with {Instance=556},claim with {EventId="report"},claim with {EventId="sands"},
            claim with {Previous="orders"},claim with {Key=key with {Attempt=8}}})Reject(host with {Claim=bad});
        foreach(var bad in new[]{host with {Unspent=false},host with {Ordered=null},host with {OfferVerified=false},
            host with {CurrentAttempt=null},host with {ClassEligible=false},
            host with {Path=path with {Victory=win with {Won=false}}},
            host with {Path=path with {Consumed=true}},
            host with {Path=path with {History=[]}},
            host with {Path=path with {History=[route[0],route[2],route[1]]}},
            host with {Path=path with {Current=route[3] with {Instance=557}}}})Reject(bad);
        Same(svc,start);
        var file=Path.GetFullPath($"synthetic-{pick}-False.json");
        var bytes=File.ReadAllBytes(file);
        Check(svc.RaubahnSettlement(ticket,key,"claim",pick,_=>throw new Exception("off read")).Reason=="off");
        Check(bytes.SequenceEqual(File.ReadAllBytes(file)));
        var ok=svc.RaubahnSettlement(ticket,key,"claim",pick,_=>host,true);
        Check(ok.Accepted && ok.Cleared && ok.Reward?.Gil==1753 && ok.Reward.Exp>0 &&
              ok.Reward.Items.SequenceEqual([new QuestRewardItemDef(claim.Item,1)]) &&
              ok.Reward.Changed.Any(s=>s.ItemId==claim.Item && s.Hq));
        paid++;
    }
    using(var svc=Open(pick))
    {
        Check(svc.RaubahnSettlement(ticket,key,"claim",pick,_=>null,true).Accepted);
        try
        {
            svc.RaubahnSettlement(ticket,key,"claim",(pick+1)%5,_=>host,true);
            throw new InvalidDataException("choice changed");
        }
        catch(RuleException ex) when(ex.Code=="operation-conflict"){conflicts++;}
        Check(!svc.RaubahnSettlement(Op(),key,"claim",pick,_=>host,true).Accepted);
        Check(!svc.QuestComplete(Op(),67137,1013038,pick).Accepted);
        var now=svc.GetInventorySnapshot(Op());
        Check(now.Gil==start.Gil+1753);
        foreach(int item in awards)
        {
            var slots=now.Slots.Where(x=>x.ItemId==item);
            Check(slots.All(x=>x.Hq) && slots.Sum(x=>x.Quantity)==(item==claim.Item?1:0));
        }
        var final=svc.GetQuestSnapshot(Op());
        Check(final.Completed.Contains(67137) && final.Active.Count==0);
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,conflicts,full}));
