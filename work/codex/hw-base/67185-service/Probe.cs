#nullable enable
using Reimagined.Runs;
using System.Text.Json;
using R=Reimagined.Runs.RunService;
using E=Reimagined.Runs.DutyObjective;
using P=Reimagined.Runs.PhysicalDuty;
using S=Reimagined.Runs.StoryDuty;
using T=Reimagined.Runs.DutyTurnIn;

var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int n=0,checks=0,denied=0,paid=0;
Operation Op()=>new($"sky67185-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
foreach(bool cid in new[]{true,false})
{
    int id=cid?67185:67204;
    var key=new R.RouteKey("offline","10",id,23);
    R.RouteLedger? host=new(key,0,null,null,null);
    R.SkyContact? contact=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"sky-test-{id}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachSkyHost((k,s)=>contact);
        return svc;
    }
    IEnumerable<R.SkyContact> Wrong(R.SkyContact c){
        yield return c with {Key=key with {Attempt=22}};
        yield return c with {Arrived=null};
        yield return c with {Triggered=false};
        yield return c with {Finished=null};
        yield return c with {Allowed=false};
        yield return c with {Cancelled=true};
        yield return c with {Instance=5860776};
        yield return c with {Slot=9};
        yield return c with {Zone=400};
        yield return c with {Kind=c.Kind==8?45:8};
        yield return c with {SeqZero=1};
        yield return c with {Base=c.Base+1};
        yield return c with {AL=1};
        yield return c with {Flag=true};
    }
    var giver=new R.SkyContact(key,0,8,cid?1013386:1012834,cid?5883615:5868094,cid?401:402,null,
        true,true,true,true,false,cid?0:null,cid?0:null,cid?false:null);
    var receiver=new R.SkyContact(key,255,cid?8:45,cid?1013111:2005465,cid?5862283:5854603,cid?419:402,cid?5:0,
        true,true,true,true,false,cid?0:null,null,null);
    var start=new R.SkyOpening(giver,0,1,true,cid?[1011887,1008193,1012494,1012492,1012125]:[1012464]);
    var end=new R.SkyEnding(receiver,cid?2:3,cid?[872,873]:[897,898,899],cid?8:2,cid?8:3,true,true,true,-1);
    long before;
    using(var svc=Open()){
        svc.CreateCharacter(Op(),"GLA");
        contact=giver;
        No(svc.TakeSky(Op(),key,start,true));
        svc.BeforeContactChain(Op(),id-1,cid?57:59);
        before=svc.GetInventorySnapshot(Op()).Gil;
        No(svc.TakeSky(Op(),key,start));
        foreach(var bad in Wrong(giver).Append(receiver)){
            contact=bad;
            No(svc.TakeSky(Op(),key,start with {Source=bad},true));
        }
        contact=null;
        No(svc.TakeSky(Op(),key,start,true));
        contact=giver;
        foreach(var bad in new[]{start with {Created=start.Created[1..]},start with {Accepted=null},
            start with {Offer=1},start with {AcceptedScene=2}, start with {Created=[1011887]}})
            No(svc.TakeSky(Op(),key,bad,true));
        var take=Op();
        var row=svc.TakeSky(take,key,start,true);
        Check(row.Accepted && row.Entry?.Seq==255 && row.Reward==null,"take "+row.Reason);
        Check(svc.TakeSky(take,key,start,true).Accepted,"retry take");
        No(svc.TakeSky(Op(),key,start,true));
    }
    var claim=Op();
    using(var svc=Open()){
        contact=receiver;
        No(svc.FinishSky(Op(),key,end,true));
        host=new(key,255,null,null,null);
        No(svc.FinishSky(Op(),key,end));
        foreach(var bad in Wrong(receiver).Append(giver).Append(giver with {Stage=255,Slot=receiver.Slot})){
            contact=bad;
            No(svc.FinishSky(Op(),key,end with {Source=bad},true));
        }
        No(svc.FinishSky(Op(),key,end,true));
        contact=receiver;
        foreach(var bad in new[]{end with {Movies=end.Movies[1..]},end with {Movies=end.Movies.Reverse().ToArray()},
            end with {Completed=false},end with {RewardAccepted=false},end with {CreditPending=false},
            end with {Completed=null},end with {Choice=0},end with {MovieScene=1},
            end with {RewardScene=3},end with {CompletionScene=2}})
            No(svc.FinishSky(Op(),key,bad,true));
        Check(svc.GetInventorySnapshot(Op()).Gil==before,"premature");
        var ack=svc.FinishSky(claim,key,end,true);
        Check(ack.Cleared && ack.Reward?.Gil==(cid?564:705),"pay "+ack.Reason);
        paid++;
    }
    using(var svc=Open()){
        Check(svc.FinishSky(claim,key,end,true).Accepted,"retry");
        No(svc.FinishSky(Op(),key,end,true));
        Check(svc.GetInventorySnapshot(Op()).Gil==before+(cid?564:705),"duplicate");
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid}));
